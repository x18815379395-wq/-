"""
MLflow集成模块
负责MLflow初始化、实验跟踪和模型版本控制
"""

import mlflow
import mlflow.sklearn
import os
from datetime import datetime
from typing import Dict, Any, Optional


class MLflowIntegration:
    """MLflow集成类，提供模型版本控制和实验跟踪功能"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化MLflow集成
        :param config: 配置信息
        """
        self.config = config
        self.experiment_name = config.get('mlflow', {}).get('experiment_name', 'leasing-due-diligence')
        self.tracking_uri = config.get('mlflow', {}).get('tracking_uri', 'http://localhost:5001')
        self.model_registry_uri = config.get('mlflow', {}).get('model_registry_uri', 'http://localhost:5001')
        
        # 初始化MLflow
        self._init_mlflow()
    
    def _init_mlflow(self):
        """初始化MLflow配置"""
        # 设置MLflow跟踪URI
        if self.tracking_uri:
            mlflow.set_tracking_uri(self.tracking_uri)
        
        # 设置MLflow模型注册表URI
        if self.model_registry_uri:
            mlflow.set_registry_uri(self.model_registry_uri)
        
        # 创建或获取实验
        mlflow.set_experiment(self.experiment_name)
    
    def start_run(self, run_name: Optional[str] = None):
        """
        开始MLflow运行
        :param run_name: 运行名称
        :return: 运行ID
        """
        run = mlflow.start_run(run_name=run_name or f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        return run.info.run_id
    
    def end_run(self, status: str = 'FINISHED'):
        """
        结束MLflow运行
        :param status: 运行状态（FINISHED, FAILED, KILLED）
        """
        mlflow.end_run(status=status)
    
    def log_params(self, params: Dict[str, Any]):
        """
        记录参数
        :param params: 参数字典
        """
        mlflow.log_params(params)
    
    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None):
        """
        记录指标
        :param metrics: 指标字典
        :param step: 步骤（可选）
        """
        mlflow.log_metrics(metrics, step=step)
    
    def log_artifact(self, local_path: str, artifact_path: Optional[str] = None):
        """
        记录 artifacts
        :param local_path: 本地文件路径
        :param artifact_path: artifacts 路径（可选）
        """
        mlflow.log_artifact(local_path, artifact_path=artifact_path)
    
    def log_model(self, model: Any, model_name: str, model_path: str = 'model', tags: Optional[Dict[str, Any]] = None):
        """
        记录模型
        :param model: 模型对象
        :param model_name: 模型名称
        :param model_path: 模型保存路径
        :param tags: 模型标签（可选）
        """
        # 使用 mlflow.sklearn 记录 sklearn 模型
        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path=model_path,
            registered_model_name=model_name,
            tags=tags
        )
    
    def log_custom_model(self, model_data: Any, model_name: str, model_type: str, model_path: str = 'custom_model', tags: Optional[Dict[str, Any]] = None):
        """
        记录自定义模型（非sklearn模型）
        :param model_data: 模型数据
        :param model_name: 模型名称
        :param model_type: 模型类型
        :param model_path: 模型保存路径
        :param tags: 模型标签（可选）
        """
        import pickle
        import tempfile
        
        # 创建临时目录保存模型
        with tempfile.TemporaryDirectory() as tmp_dir:
            # 保存模型到临时目录
            model_file_path = os.path.join(tmp_dir, f"model_{model_type}.pkl")
            with open(model_file_path, 'wb') as f:
                pickle.dump(model_data, f)
            
            # 记录模型文件
            mlflow.log_artifact(model_file_path, artifact_path=model_path)
            
            # 如果需要注册模型，这里可以添加注册逻辑
            if tags:
                mlflow.set_tags(tags)
    
    def get_latest_model_version(self, model_name: str, stage: Optional[str] = None):
        """
        获取最新模型版本
        :param model_name: 模型名称
        :param stage: 模型阶段（可选：Staging, Production, Archived）
        :return: 最新模型版本信息
        """
        from mlflow.tracking import MlflowClient
        
        client = MlflowClient()
        if stage:
            # 获取特定阶段的最新模型
            versions = client.get_latest_versions(model_name, stages=[stage])
        else:
            # 获取所有版本的最新模型
            versions = client.get_latest_versions(model_name)
        
        if versions:
            return versions[0]
        return None
    
    def load_model(self, model_name: str, version: Optional[str] = None, stage: Optional[str] = None):
        """
        加载模型
        :param model_name: 模型名称
        :param version: 模型版本（可选）
        :param stage: 模型阶段（可选：Staging, Production, Archived）
        :return: 加载的模型
        """
        if version:
            model_uri = f"models:/{model_name}/{version}"
        elif stage:
            model_uri = f"models:/{model_name}/{stage}"
        else:
            # 获取最新版本
            latest_version = self.get_latest_model_version(model_name)
            if latest_version:
                model_uri = f"models:/{model_name}/{latest_version.version}"
            else:
                raise Exception(f"No model found for {model_name}")
        
        return mlflow.sklearn.load_model(model_uri)
    
    def log_financial_ratios(self, ratios: Dict[str, float], step: Optional[int] = None):
        """
        记录财务比率
        :param ratios: 财务比率字典
        :param step: 步骤（可选）
        """
        # 筛选出数值类型的比率进行记录
        numeric_ratios = {k: v for k, v in ratios.items() if isinstance(v, (int, float))}
        self.log_metrics(numeric_ratios, step=step)
    
    def log_risk_assessment(self, risk_assessment: Dict[str, Any], step: Optional[int] = None):
        """
        记录风险评估结果
        :param risk_assessment: 风险评估结果
        :param step: 步骤（可选）
        """
        # 记录总体风险评分
        if 'overall_risk_score' in risk_assessment:
            self.log_metrics({'overall_risk_score': risk_assessment['overall_risk_score']}, step=step)
        
        # 记录各风险类别得分
        if 'risk_category_scores' in risk_assessment:
            self.log_metrics(risk_assessment['risk_category_scores'], step=step)
    
    def set_tag(self, key: str, value: Any):
        """
        设置标签
        :param key: 标签键
        :param value: 标签值
        """
        mlflow.set_tag(key, value)
    
    def set_tags(self, tags: Dict[str, Any]):
        """
        设置多个标签
        :param tags: 标签字典
        """
        mlflow.set_tags(tags)