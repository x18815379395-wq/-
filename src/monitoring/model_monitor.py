"""
模型监控和告警系统
负责监控模型性能、检测数据漂移、识别异常，并发送告警
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, Any, List, Tuple
import time
import datetime
import json
import os
from sklearn.metrics import (accuracy_score, precision_score, recall_score, 
                           f1_score, roc_auc_score, confusion_matrix)
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import LocalOutlierFactor
from sklearn.decomposition import PCA
from scipy.stats import ks_2samp, chi2_contingency
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import slack_sdk

from src.models.mlflow_integration import MLflowIntegration


class ModelMonitor:
    """
    模型监控和告警系统类
    负责监控模型性能、检测数据漂移、识别异常，并发送告警
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化模型监控系统
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.mlflow = MLflowIntegration(config)
        self.scaler = StandardScaler()
        self.drift_detectors = {}
        self.anomaly_detectors = {}
        self.alert_channels = config.get('monitoring', {}).get('alert_channels', [])
        self.performance_history = []
        self.drift_history = []
        self.anomaly_history = []
        
        # 加载监控配置
        self.monitoring_config = config.get('monitoring', {
            'performance_metrics': ['accuracy', 'precision', 'recall', 'f1_score'],
            'drift_detection': {
                'enabled': True,
                'threshold': 0.05
            },
            'anomaly_detection': {
                'enabled': True,
                'threshold': 0.05
            },
            'alerts': {
                'enabled': True,
                'thresholds': {
                    'performance_drop': 0.1,
                    'drift_detected': 0.05
                }
            }
        })
        
        # 初始化告警客户端
        self._init_alert_clients()
        
        self.logger.info("模型监控系统初始化完成")
    
    def _init_alert_clients(self):
        """
        初始化告警客户端
        """
        # 初始化邮件客户端
        self.email_client = None
        if 'email' in self.alert_channels:
            email_config = self.config.get('monitoring', {}).get('email', {})
            if all(key in email_config for key in ['smtp_server', 'smtp_port', 'username', 'password', 'recipients']):
                self.email_client = {
                    'smtp_server': email_config['smtp_server'],
                    'smtp_port': email_config['smtp_port'],
                    'username': email_config['username'],
                    'password': email_config['password'],
                    'recipients': email_config['recipients']
                }
            else:
                self.logger.warning("邮件告警配置不完整，邮件告警将不可用")
        
        # 初始化Slack客户端
        self.slack_client = None
        if 'slack' in self.alert_channels:
            slack_token = self.config.get('monitoring', {}).get('slack', {}).get('token')
            if slack_token:
                self.slack_client = slack_sdk.WebClient(token=slack_token)
            else:
                self.logger.warning("Slack告警配置不完整，Slack告警将不可用")
    
    def monitor_model_performance(self, y_true: pd.Series, y_pred: pd.Series, y_pred_proba: np.ndarray = None, model_name: str = "risk_model") -> Dict[str, Any]:
        """
        监控模型性能
        :param y_true: 真实标签
        :param y_pred: 预测标签
        :param y_pred_proba: 预测概率
        :param model_name: 模型名称
        :return: 模型性能监控结果
        """
        performance = {
            'timestamp': datetime.datetime.now().isoformat(),
            'model_name': model_name,
            'metrics': {}
        }
        
        # 计算基本指标
        performance['metrics']['accuracy'] = accuracy_score(y_true, y_pred)
        performance['metrics']['precision'] = precision_score(y_true, y_pred, average='weighted')
        performance['metrics']['recall'] = recall_score(y_true, y_pred, average='weighted')
        performance['metrics']['f1_score'] = f1_score(y_true, y_pred, average='weighted')
        
        # 计算混淆矩阵
        cm = confusion_matrix(y_true, y_pred)
        performance['metrics']['confusion_matrix'] = cm.tolist()
        
        # 计算ROC AUC（如果有概率）
        if y_pred_proba is not None:
            if len(np.unique(y_true)) == 2:
                performance['metrics']['roc_auc'] = roc_auc_score(y_true, y_pred_proba)
            else:
                performance['metrics']['roc_auc_ovr'] = roc_auc_score(y_true, y_pred_proba, multi_class='ovr', average='weighted')
        
        # 记录性能历史
        self.performance_history.append(performance)
        
        # 记录到MLflow
        with self.mlflow.start_run(run_name=f"{model_name}_performance_monitoring", nested=True):
            self.mlflow.set_tags({'model_name': model_name})
            self.mlflow.log_metrics(performance['metrics'])
        
        # 检查性能下降
        self._check_performance_drop(performance, model_name)
        
        return performance
    
    def detect_data_drift(self, reference_data: pd.DataFrame, current_data: pd.DataFrame, model_name: str = "risk_model") -> Dict[str, Any]:
        """
        检测数据漂移
        :param reference_data: 参考数据（训练数据）
        :param current_data: 当前数据（新数据）
        :param model_name: 模型名称
        :return: 数据漂移检测结果
        """
        drift_result = {
            'timestamp': datetime.datetime.now().isoformat(),
            'model_name': model_name,
            'detected': False,
            'metrics': {},
            'drift_by_feature': {}
        }
        
        # 确保数据列一致
        common_columns = list(set(reference_data.columns) & set(current_data.columns))
        if not common_columns:
            self.logger.warning("参考数据和当前数据没有共同列，无法检测数据漂移")
            return drift_result
        
        reference_data = reference_data[common_columns]
        current_data = current_data[common_columns]
        
        # 初始化漂移检测
        drift_detected = False
        total_ks_score = 0
        
        # 对每一列进行漂移检测
        for col in common_columns:
            ref_col = reference_data[col].dropna()
            curr_col = current_data[col].dropna()
            
            # 只处理数值型列
            if pd.api.types.is_numeric_dtype(ref_col) and pd.api.types.is_numeric_dtype(curr_col):
                # 使用KS检验检测漂移
                ks_stat, p_value = ks_2samp(ref_col, curr_col)
                
                drift_by_feature = {
                    'ks_statistic': ks_stat,
                    'p_value': p_value,
                    'drift_detected': p_value < self.monitoring_config['drift_detection']['threshold']
                }
                
                drift_result['drift_by_feature'][col] = drift_by_feature
                total_ks_score += ks_stat
                
                if drift_by_feature['drift_detected']:
                    drift_detected = True
            
        # 计算平均KS分数
        if common_columns:
            avg_ks_score = total_ks_score / len(common_columns)
            drift_result['metrics']['avg_ks_score'] = avg_ks_score
            drift_result['metrics']['total_drifted_features'] = sum(1 for col in drift_result['drift_by_feature'] if drift_result['drift_by_feature'][col]['drift_detected'])
            drift_result['metrics']['total_features'] = len(drift_result['drift_by_feature'])
            
            # 确定是否检测到漂移
            drift_result['detected'] = drift_detected
        
        # 记录漂移历史
        self.drift_history.append(drift_result)
        
        # 记录到MLflow
        with self.mlflow.start_run(run_name=f"{model_name}_drift_detection", nested=True):
            self.mlflow.set_tags({'model_name': model_name})
            self.mlflow.log_metrics(drift_result['metrics'])
        
        # 检查漂移并发送告警
        if drift_result['detected']:
            self._send_alert(
                "DATA_DRIFT_DETECTED",
                f"模型 {model_name} 检测到数据漂移",
                f"检测到 {drift_result['metrics']['total_drifted_features']} 个特征漂移，平均KS分数: {drift_result['metrics']['avg_ks_score']:.4f}",
                drift_result
            )
        
        return drift_result
    
    def detect_anomalies(self, data: pd.DataFrame, model_name: str = "risk_model") -> Dict[str, Any]:
        """
        检测异常数据
        :param data: 要检测的数据
        :param model_name: 模型名称
        :return: 异常检测结果
        """
        anomaly_result = {
            'timestamp': datetime.datetime.now().isoformat(),
            'model_name': model_name,
            'detected': False,
            'metrics': {},
            'anomalies': []
        }
        
        # 初始化异常检测器（如果尚未初始化）
        if model_name not in self.anomaly_detectors:
            self.anomaly_detectors[model_name] = LocalOutlierFactor(n_neighbors=20, contamination=0.05)
            # 使用PCA降维（如果特征数量较多）
            if len(data.columns) > 10:
                self.anomaly_detectors[model_name] = {
                    'pca': PCA(n_components=10),
                    'lof': LocalOutlierFactor(n_neighbors=20, contamination=0.05)
                }
        
        # 检测异常
        try:
            detector = self.anomaly_detectors[model_name]
            X = data.dropna()
            
            if isinstance(detector, dict):
                # 使用PCA+LOF检测
                X_pca = detector['pca'].fit_transform(X)
                y_pred = detector['lof'].fit_predict(X_pca)
            else:
                # 使用LOF检测
                y_pred = detector.fit_predict(X)
            
            # 识别异常点
            anomalies = X[y_pred == -1]
            
            # 更新结果
            anomaly_result['anomalies'] = anomalies.index.tolist()
            anomaly_result['detected'] = len(anomalies) > 0
            anomaly_result['metrics'] = {
                'total_anomalies': len(anomalies),
                'anomaly_percentage': len(anomalies) / len(data) * 100
            }
            
            # 记录异常历史
            self.anomaly_history.append(anomaly_result)
            
            # 记录到MLflow
            with self.mlflow.start_run(run_name=f"{model_name}_anomaly_detection", nested=True):
                self.mlflow.set_tags({'model_name': model_name})
                self.mlflow.log_metrics(anomaly_result['metrics'])
            
            # 检查异常并发送告警
            if anomaly_result['detected']:
                self._send_alert(
                    "ANOMALIES_DETECTED",
                    f"模型 {model_name} 检测到异常数据",
                    f"检测到 {anomaly_result['metrics']['total_anomalies']} 个异常数据点，占比: {anomaly_result['metrics']['anomaly_percentage']:.2f}%",
                    anomaly_result
                )
        
        except Exception as e:
            self.logger.error(f"异常检测失败: {e}")
        
        return anomaly_result
    
    def _check_performance_drop(self, performance: Dict[str, Any], model_name: str):
        """
        检查性能下降
        :param performance: 当前性能
        :param model_name: 模型名称
        """
        # 只检查最近的性能数据
        if len(self.performance_history) < 2:
            return
        
        current_metrics = performance['metrics']
        previous_metrics = self.performance_history[-2]['metrics']
        
        # 检查每个指标的下降情况
        for metric in self.monitoring_config['performance_metrics']:
            if metric in current_metrics and metric in previous_metrics:
                current_value = current_metrics[metric]
                previous_value = previous_metrics[metric]
                
                # 计算性能下降百分比
                if previous_value > 0:
                    performance_drop = (previous_value - current_value) / previous_value
                    
                    # 检查是否超过阈值
                    if performance_drop > self.monitoring_config['alerts']['thresholds']['performance_drop']:
                        self._send_alert(
                            "PERFORMANCE_DROP",
                            f"模型 {model_name} 性能下降",
                            f"{metric} 指标从 {previous_value:.4f} 下降到 {current_value:.4f}，下降幅度: {performance_drop:.2%}",
                            {
                                'metric': metric,
                                'previous_value': previous_value,
                                'current_value': current_value,
                                'performance_drop': performance_drop
                            }
                        )
    
    def _send_alert(self, alert_type: str, subject: str, message: str, details: Dict[str, Any]):
        """
        发送告警
        :param alert_type: 告警类型
        :param subject: 告警主题
        :param message: 告警消息
        :param details: 告警详情
        """
        if not self.monitoring_config['alerts']['enabled']:
            self.logger.info(f"告警已禁用，跳过发送告警: {subject}")
            return
        
        self.logger.info(f"发送告警: {alert_type} - {subject}")
        
        # 发送邮件告警
        if self.email_client and 'email' in self.alert_channels:
            self._send_email_alert(alert_type, subject, message, details)
        
        # 发送Slack告警
        if self.slack_client and 'slack' in self.alert_channels:
            self._send_slack_alert(alert_type, subject, message, details)
    
    def _send_email_alert(self, alert_type: str, subject: str, message: str, details: Dict[str, Any]):
        """
        发送邮件告警
        :param alert_type: 告警类型
        :param subject: 告警主题
        :param message: 告警消息
        :param details: 告警详情
        """
        try:
            # 创建邮件
            msg = MIMEMultipart()
            msg['From'] = self.email_client['username']
            msg['To'] = ', '.join(self.email_client['recipients'])
            msg['Subject'] = f"[ALERT] {alert_type}: {subject}"
            
            # 添加邮件正文
            email_body = f"{message}\n\n详细信息:\n{json.dumps(details, indent=2)}"
            msg.attach(MIMEText(email_body, 'plain'))
            
            # 发送邮件
            with smtplib.SMTP(self.email_client['smtp_server'], self.email_client['smtp_port']) as server:
                server.starttls()
                server.login(self.email_client['username'], self.email_client['password'])
                server.send_message(msg)
            
            self.logger.info(f"邮件告警发送成功: {subject}")
        except Exception as e:
            self.logger.error(f"发送邮件告警失败: {e}")
    
    def _send_slack_alert(self, alert_type: str, subject: str, message: str, details: Dict[str, Any]):
        """
        发送Slack告警
        :param alert_type: 告警类型
        :param subject: 告警主题
        :param message: 告警消息
        :param details: 告警详情
        """
        try:
            slack_channel = self.config.get('monitoring', {}).get('slack', {}).get('channel', '#alerts')
            
            # 格式化Slack消息
            slack_message = {
                "channel": slack_channel,
                "text": f"*[ALERT] {alert_type}*: {subject}",
                "attachments": [
                    {
                        "color": "danger",
                        "title": subject,
                        "text": message,
                        "fields": [
                            {
                                "title": "时间",
                                "value": datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                "short": True
                            },
                            {
                                "title": "告警类型",
                                "value": alert_type,
                                "short": True
                            }
                        ],
                        "footer": "模型监控系统"
                    }
                ]
            }
            
            # 发送Slack消息
            response = self.slack_client.chat_postMessage(**slack_message)
            self.logger.info(f"Slack告警发送成功: {subject}")
        except Exception as e:
            self.logger.error(f"发送Slack告警失败: {e}")
    
    def generate_monitoring_report(self, model_name: str = None, time_range: str = "7d") -> str:
        """
        生成监控报告
        :param model_name: 模型名称（可选）
        :param time_range: 时间范围（7d, 30d, 90d）
        :return: 监控报告
        """
        report = ["# 模型监控报告"]
        report.append(f"**生成时间**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**时间范围**: {time_range}")
        if model_name:
            report.append(f"**模型名称**: {model_name}")
        report.append("")
        
        # 1. 性能监控摘要
        report.append("## 1. 性能监控摘要")
        if self.performance_history:
            # 过滤最近的性能数据
            recent_performance = self._get_recent_history(self.performance_history, time_range)
            if recent_performance:
                latest_performance = recent_performance[-1]
                report.append("| 指标 | 最新值 |")
                report.append("|------|--------|")
                for metric, value in latest_performance['metrics'].items():
                    if isinstance(value, (int, float)):
                        report.append(f"| {metric} | {value:.4f} |")
        report.append("")
        
        # 2. 数据漂移摘要
        report.append("## 2. 数据漂移摘要")
        if self.drift_history:
            recent_drift = self._get_recent_history(self.drift_history, time_range)
            if recent_drift:
                drift_count = sum(1 for drift in recent_drift if drift['detected'])
                report.append(f"检测到漂移的次数: {drift_count} / {len(recent_drift)}")
        report.append("")
        
        # 3. 异常检测摘要
        report.append("## 3. 异常检测摘要")
        if self.anomaly_history:
            recent_anomalies = self._get_recent_history(self.anomaly_history, time_range)
            if recent_anomalies:
                anomaly_count = sum(1 for anomaly in recent_anomalies if anomaly['detected'])
                report.append(f"检测到异常的次数: {anomaly_count} / {len(recent_anomalies)}")
        report.append("")
        
        # 4. 告警摘要
        report.append("## 4. 告警摘要")
        # 这里可以添加告警历史统计
        report.append("")
        
        return "\n".join(report)
    
    def _get_recent_history(self, history: List[Dict[str, Any]], time_range: str) -> List[Dict[str, Any]]:
        """
        获取最近的历史数据
        :param history: 历史数据列表
        :param time_range: 时间范围
        :return: 最近的历史数据
        """
        # 计算时间范围的秒数
        time_ranges = {
            "7d": 7 * 24 * 3600,
            "30d": 30 * 24 * 3600,
            "90d": 90 * 24 * 3600
        }
        
        if time_range not in time_ranges:
            time_range = "7d"
        
        cutoff_time = datetime.datetime.now() - datetime.timedelta(seconds=time_ranges[time_range])
        
        # 过滤最近的历史数据
        return [item for item in history if datetime.datetime.fromisoformat(item['timestamp']) >= cutoff_time]
    
    def save_monitoring_data(self, file_path: str):
        """
        保存监控数据
        :param file_path: 保存路径
        """
        monitoring_data = {
            'performance_history': self.performance_history,
            'drift_history': self.drift_history,
            'anomaly_history': self.anomaly_history,
            'config': self.monitoring_config,
            'last_updated': datetime.datetime.now().isoformat()
        }
        
        try:
            with open(file_path, 'w') as f:
                json.dump(monitoring_data, f, indent=2, default=str)
            self.logger.info(f"监控数据已保存到: {file_path}")
        except Exception as e:
            self.logger.error(f"保存监控数据失败: {e}")
    
    def load_monitoring_data(self, file_path: str):
        """
        加载监控数据
        :param file_path: 加载路径
        """
        try:
            with open(file_path, 'r') as f:
                monitoring_data = json.load(f)
            
            self.performance_history = monitoring_data.get('performance_history', [])
            self.drift_history = monitoring_data.get('drift_history', [])
            self.anomaly_history = monitoring_data.get('anomaly_history', [])
            
            self.logger.info(f"监控数据已从: {file_path} 加载")
        except Exception as e:
            self.logger.error(f"加载监控数据失败: {e}")
    
    def run_continuous_monitoring(self, model, reference_data: pd.DataFrame, current_data: pd.DataFrame, 
                                 y_true: pd.Series = None, y_pred: pd.Series = None, 
                                 y_pred_proba: np.ndarray = None, 
                                 model_name: str = "risk_model") -> Dict[str, Any]:
        """
        运行连续监控
        :param model: 模型对象
        :param reference_data: 参考数据
        :param current_data: 当前数据
        :param y_true: 真实标签
        :param y_pred: 预测标签
        :param y_pred_proba: 预测概率
        :param model_name: 模型名称
        :return: 监控结果
        """
        monitoring_results = {
            'timestamp': datetime.datetime.now().isoformat(),
            'model_name': model_name
        }
        
        # 1. 数据漂移检测
        if self.monitoring_config['drift_detection']['enabled']:
            monitoring_results['drift_detection'] = self.detect_data_drift(reference_data, current_data, model_name)
        
        # 2. 异常检测
        if self.monitoring_config['anomaly_detection']['enabled']:
            monitoring_results['anomaly_detection'] = self.detect_anomalies(current_data, model_name)
        
        # 3. 性能监控
        if y_true is not None and y_pred is not None:
            monitoring_results['performance'] = self.monitor_model_performance(y_true, y_pred, y_pred_proba, model_name)
        
        return monitoring_results
    
    def get_performance_trend(self, metric: str, model_name: str = None, time_range: str = "7d") -> List[Tuple[str, float]]:
        """
        获取性能趋势
        :param metric: 指标名称
        :param model_name: 模型名称
        :param time_range: 时间范围
        :return: 性能趋势数据
        """
        # 过滤最近的性能数据
        recent_performance = self._get_recent_history(self.performance_history, time_range)
        
        # 过滤特定模型的数据
        if model_name:
            recent_performance = [p for p in recent_performance if p['model_name'] == model_name]
        
        # 提取指标趋势
        trend = []
        for performance in recent_performance:
            if metric in performance['metrics']:
                timestamp = performance['timestamp']
                value = performance['metrics'][metric]
                trend.append((timestamp, value))
        
        return trend
    
    def reset_monitoring(self):
        """
        重置监控数据
        """
        self.performance_history = []
        self.drift_history = []
        self.anomaly_history = []
        self.logger.info("监控数据已重置")
