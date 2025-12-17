"""
机器学习风险评估模型
负责训练和评估多种机器学习模型，用于风险评估
"""

import pandas as pd
import numpy as np
import logging
import matplotlib
matplotlib.use('Agg')  # Set non-interactive backend
from typing import Dict, Any, List, Tuple
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, AdaBoostClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import (accuracy_score, precision_score, recall_score, 
                           f1_score, roc_auc_score, confusion_matrix, 
                           classification_report)
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.pipeline import Pipeline
import joblib

from src.models.mlflow_integration import MLflowIntegration


class MLRiskModel:
    """
    机器学习风险评估模型类
    支持多种机器学习算法，用于风险评估和预测
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化机器学习风险评估模型
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.mlflow = MLflowIntegration(config)
        self.models = {
            'random_forest': RandomForestClassifier(random_state=42),
            'gradient_boosting': GradientBoostingClassifier(random_state=42),
            'decision_tree': DecisionTreeClassifier(random_state=42),
            'adaboost': AdaBoostClassifier(random_state=42),
            'svm': SVC(random_state=42, probability=True),
            'logistic_regression': LogisticRegression(random_state=42, max_iter=1000),
            'mlp': MLPClassifier(random_state=42, max_iter=2000)
        }
        self.best_model = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.logger.info("机器学习风险评估模型初始化完成")
    
    def train_models(self, X: pd.DataFrame, y: pd.Series, model_types: List[str] = None) -> Dict[str, Any]:
        """
        训练多种机器学习模型
        :param X: 特征数据
        :param y: 目标数据
        :param model_types: 要训练的模型类型列表，None表示训练所有模型
        :return: 模型训练结果
        """
        if model_types is None:
            model_types = list(self.models.keys())
        
        # 检查模型类型是否有效
        invalid_types = [mt for mt in model_types if mt not in self.models.keys()]
        if invalid_types:
            self.logger.warning(f"无效的模型类型: {invalid_types}，将被跳过")
            model_types = [mt for mt in model_types if mt in self.models.keys()]
        
        results = {}
        best_score = 0
        best_model_type = None
        
        # 开始MLflow运行
        self.mlflow.start_run(run_name="risk_model_training")
        
        try:
            # 记录训练参数
            self.mlflow.log_params({
                'model_types': model_types,
                'training_samples': len(X),
                'features': list(X.columns),
                'target_classes': list(y.unique())
            })
            
            # 划分训练集和测试集
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # 标准化特征
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # 编码目标变量
            y_train_encoded = self.label_encoder.fit_transform(y_train)
            y_test_encoded = self.label_encoder.transform(y_test)
            
            for model_type in model_types:
                self.logger.info(f"开始训练 {model_type} 模型")
                
                # 创建模型管道
                pipeline = Pipeline([
                    ('scaler', self.scaler),
                    ('model', self.models[model_type])
                ])
                
                # 训练模型
                pipeline.fit(X_train, y_train_encoded)
                
                # 评估模型
                y_pred = pipeline.predict(X_test)
                y_pred_proba = pipeline.predict_proba(X_test)[:, 1] if hasattr(pipeline, 'predict_proba') else None
                
                # 计算评估指标
                metrics = self._calculate_metrics(y_test_encoded, y_pred, y_pred_proba)
                
                # 交叉验证
                cv_scores = cross_val_score(pipeline, X, y_train_encoded, cv=5, scoring='f1_macro')
                metrics['cv_mean_score'] = cv_scores.mean()
                metrics['cv_std_score'] = cv_scores.std()
                
                # 记录模型和结果
                results[model_type] = {
                    'model': pipeline,
                    'metrics': metrics,
                    'cv_scores': cv_scores
                }
                
                # 记录到MLflow
                self.mlflow.set_tags({'model_type': model_type})
                self.mlflow.log_metrics(metrics)
                self.mlflow.log_model(pipeline, model_name=f"risk_model_{model_type}")
                
                # 更新最佳模型
                if metrics['f1_score'] > best_score:
                    best_score = metrics['f1_score']
                    best_model_type = model_type
                    self.best_model = pipeline
                
                self.logger.info(f"{model_type} 模型训练完成，F1分数: {metrics['f1_score']:.4f}")
            
            # 记录最佳模型
            if best_model_type:
                self.mlflow.set_tags({'best_model_type': best_model_type})
                self.mlflow.log_params({'best_model': best_model_type})
                self.logger.info(f"最佳模型: {best_model_type}，F1分数: {best_score:.4f}")
            
            # 保存模型
            self._save_models(results)
            
        except Exception as e:
            self.logger.error(f"训练模型时出现错误: {e}")
            self.mlflow.end_run(status='FAILED')
            raise
        finally:
            self.mlflow.end_run()
        
        return results
    
    def predict(self, X: pd.DataFrame, model_type: str = None) -> Dict[str, Any]:
        """
        使用训练好的模型进行预测
        :param X: 特征数据
        :param model_type: 要使用的模型类型，None表示使用最佳模型
        :return: 预测结果
        """
        if model_type and model_type not in self.models.keys():
            raise ValueError(f"无效的模型类型: {model_type}")
        
        # 选择模型
        if model_type:
            model = self.models.get(model_type)
            if model is None:
                raise ValueError(f"模型 {model_type} 未训练")
        else:
            model = self.best_model
            if model is None:
                raise ValueError("没有训练好的最佳模型")
        
        # 预测
        y_pred = model.predict(X)
        y_pred_proba = model.predict_proba(X)[:, 1] if hasattr(model, 'predict_proba') else None
        
        # 转换预测结果
        y_pred_labels = self.label_encoder.inverse_transform(y_pred)
        
        return {
            'predictions': y_pred_labels,
            'prediction_probs': y_pred_proba,
            'model_type': model_type or 'best_model'
        }
    
    def _calculate_metrics(self, y_true: np.ndarray, y_pred: np.ndarray, y_pred_proba: np.ndarray = None) -> Dict[str, float]:
        """
        计算模型评估指标
        :param y_true: 真实标签
        :param y_pred: 预测标签
        :param y_pred_proba: 预测概率
        :return: 评估指标字典
        """
        metrics = {
            'accuracy': accuracy_score(y_true, y_pred),
            'precision': precision_score(y_true, y_pred, average='weighted'),
            'recall': recall_score(y_true, y_pred, average='weighted'),
            'f1_score': f1_score(y_true, y_pred, average='weighted')
        }
        
        if y_pred_proba is not None:
            if len(np.unique(y_true)) == 2:
                metrics['roc_auc'] = roc_auc_score(y_true, y_pred_proba)
            else:
                metrics['roc_auc_ovr'] = roc_auc_score(y_true, y_pred_proba, multi_class='ovr', average='weighted')
        
        return metrics
    
    def _save_models(self, results: Dict[str, Any]):
        """
        保存训练好的模型
        :param results: 模型训练结果
        """
        import os
        
        # 创建模型保存目录
        model_dir = "models"
        os.makedirs(model_dir, exist_ok=True)
        
        # 保存最佳模型
        if self.best_model:
            best_model_path = os.path.join(model_dir, "best_risk_model.joblib")
            joblib.dump({
                'model': self.best_model,
                'scaler': self.scaler,
                'label_encoder': self.label_encoder
            }, best_model_path)
            self.logger.info(f"最佳模型已保存到: {best_model_path}")
        
        # 保存所有训练好的模型
        for model_type, result in results.items():
            model_path = os.path.join(model_dir, f"risk_model_{model_type}.joblib")
            joblib.dump({
                'model': result['model'],
                'metrics': result['metrics'],
                'scaler': self.scaler,
                'label_encoder': self.label_encoder
            }, model_path)
            self.logger.info(f"{model_type} 模型已保存到: {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """
        加载保存的模型
        :param model_path: 模型文件路径
        """
        import joblib
        
        try:
            model_data = joblib.load(model_path)
            self.best_model = model_data['model']
            self.scaler = model_data['scaler']
            self.label_encoder = model_data['label_encoder']
            self.logger.info(f"成功加载模型: {model_path}")
        except Exception as e:
            self.logger.error(f"加载模型失败: {e}")
            raise
    
    def get_feature_importance(self, model_type: str = None) -> Dict[str, float]:
        """
        获取模型的特征重要性
        :param model_type: 模型类型，None表示使用最佳模型
        :return: 特征重要性字典
        """
        # 选择模型
        if model_type:
            model = self.models.get(model_type)
            if model is None:
                raise ValueError(f"模型 {model_type} 未训练")
        else:
            model = self.best_model
            if model is None:
                raise ValueError("没有训练好的最佳模型")
        
        # 获取模型的特征重要性
        if hasattr(model, 'feature_importances_'):
            importances = model.feature_importances_
        elif hasattr(model.named_steps['model'], 'feature_importances_'):
            importances = model.named_steps['model'].feature_importances_
        elif hasattr(model, 'coef_'):
            importances = np.abs(model.coef_[0])
        elif hasattr(model.named_steps['model'], 'coef_'):
            importances = np.abs(model.named_steps['model'].coef_[0])
        else:
            raise ValueError(f"模型 {model_type} 不支持特征重要性计算")
        
        # 假设特征名称在scaler中保存
        if hasattr(self.scaler, 'feature_names_in_'):
            features = self.scaler.feature_names_in_
        else:
            raise ValueError("无法获取特征名称")
        
        # 按重要性排序
        importance_dict = dict(zip(features, importances))
        sorted_importance = dict(sorted(importance_dict.items(), key=lambda x: x[1], reverse=True))
        
        return sorted_importance
    
    def generate_model_report(self, results: Dict[str, Any]) -> str:
        """
        生成模型训练报告
        :param results: 模型训练结果
        :return: 模型训练报告
        """
        report = ["# 机器学习风险评估模型训练报告"]
        report.append("")
        
        # 总体概览
        report.append("## 1. 总体概览")
        report.append(f"训练模型数量: {len(results)}")
        
        # 最佳模型
        best_model = max(results.items(), key=lambda x: x[1]['metrics']['f1_score'])
        report.append(f"最佳模型: {best_model[0]}")
        report.append(f"最佳F1分数: {best_model[1]['metrics']['f1_score']:.4f}")
        report.append("")
        
        # 模型性能对比
        report.append("## 2. 模型性能对比")
        report.append("| 模型 | 准确率 | 精确率 | 召回率 | F1分数 | 交叉验证均值 | 交叉验证标准差 |")
        report.append("|------|--------|--------|--------|--------|--------------|----------------|")
        
        for model_type, result in results.items():
            metrics = result['metrics']
            report.append(f"| {model_type} | {metrics['accuracy']:.4f} | {metrics['precision']:.4f} | {metrics['recall']:.4f} | {metrics['f1_score']:.4f} | {metrics['cv_mean_score']:.4f} | {metrics['cv_std_score']:.4f} |")
        
        report.append("")
        
        # 详细模型信息
        report.append("## 3. 详细模型信息")
        
        for model_type, result in results.items():
            report.append(f"### {model_type} 模型")
            report.append("| 指标 | 值 |")
            report.append("|------|-----|")
            
            for metric_name, metric_value in result['metrics'].items():
                report.append(f"| {metric_name} | {metric_value:.4f} |")
            
            report.append("")
        
        # 特征重要性
        report.append("## 4. 特征重要性")
        try:
            feature_importance = self.get_feature_importance()
            report.append("| 特征 | 重要性 |")
            report.append("|------|--------|")
            
            for feature, importance in list(feature_importance.items())[:10]:  # 只显示前10个重要特征
                report.append(f"| {feature} | {importance:.4f} |")
            
            if len(feature_importance) > 10:
                report.append(f"| ... | ... |")
                report.append(f"| 总计 | {len(feature_importance)} |")
        except Exception as e:
            report.append(f"无法计算特征重要性: {e}")
        
        report.append("")
        report.append(f"**报告生成时间**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return "\n".join(report)
    
    def prepare_data(self, financial_ratios: Dict[str, float], risk_level: str = None) -> pd.DataFrame:
        """
        准备模型训练数据
        :param financial_ratios: 财务比率字典
        :param risk_level: 风险等级（可选，用于训练数据）
        :return: 准备好的数据
        """
        # 转换为DataFrame
        df = pd.DataFrame([financial_ratios])
        
        # 处理缺失值
        df = df.fillna(0)
        
        # 标准化数据
        if hasattr(self.scaler, 'mean_'):
            df = pd.DataFrame(self.scaler.transform(df), columns=df.columns)
        
        return df
    
    def train_from_ratios(self, ratios_list: List[Dict[str, float]], risk_levels: List[str]) -> Dict[str, Any]:
        """
        从财务比率列表和风险等级列表训练模型
        :param ratios_list: 财务比率字典列表
        :param risk_levels: 风险等级列表
        :return: 模型训练结果
        """
        # 转换为DataFrame
        X = pd.DataFrame(ratios_list)
        y = pd.Series(risk_levels)
        
        # 处理缺失值
        X = X.fillna(0)
        
        # 训练模型
        return self.train_models(X, y)
    
    def predict_from_ratios(self, ratios: Dict[str, float], model_type: str = None) -> Dict[str, Any]:
        """
        从财务比率预测风险等级
        :param ratios: 财务比率字典
        :param model_type: 模型类型
        :return: 预测结果
        """
        # 准备数据
        X = self.prepare_data(ratios)
        
        # 预测
        return self.predict(X, model_type)
    
    def hyperparameter_tuning(self, X: pd.DataFrame, y: pd.Series, model_type: str, param_grid: Dict[str, Any] = None, 
                              tuning_method: str = 'grid', n_iter: int = 100, random_state: int = 42) -> Dict[str, Any]:
        """
        模型超参数调优
        :param X: 特征数据
        :param y: 目标数据
        :param model_type: 模型类型
        :param param_grid: 超参数网格，如果为None则使用默认参数范围
        :param tuning_method: 调优方法 (grid: 网格搜索, random: 随机搜索, bayesian: 贝叶斯优化)
        :param n_iter: 随机搜索或贝叶斯优化的迭代次数
        :param random_state: 随机种子
        :return: 调优结果
        """
        if model_type not in self.models.keys():
            raise ValueError(f"无效的模型类型: {model_type}")
        
        # 如果没有提供参数网格，使用默认参数范围
        if param_grid is None:
            param_grid = self._get_default_param_grid(model_type)
        
        # 开始MLflow运行
        self.mlflow.start_run(run_name=f"{model_type}_hyperparameter_tuning_{tuning_method}")
        
        try:
            # 记录调优参数
            self.mlflow.log_params({
                'model_type': model_type,
                'tuning_method': tuning_method,
                'param_grid': param_grid,
                'n_iter': n_iter,
                'random_state': random_state,
                'tuning_samples': len(X)
            })
            
            # 创建模型
            model = self.models[model_type]
            
            # 根据调优方法选择不同的调参器
            if tuning_method == 'grid':
                from sklearn.model_selection import GridSearchCV
                tuner = GridSearchCV(
                    model,
                    param_grid,
                    cv=5,
                    scoring='f1_macro',
                    n_jobs=-1,
                    verbose=1,
                    refit=True
                )
            elif tuning_method == 'random':
                from sklearn.model_selection import RandomizedSearchCV
                tuner = RandomizedSearchCV(
                    model,
                    param_distributions=param_grid,
                    n_iter=n_iter,
                    cv=5,
                    scoring='f1_macro',
                    n_jobs=-1,
                    verbose=1,
                    random_state=random_state,
                    refit=True
                )
            elif tuning_method == 'bayesian':
                # 尝试导入贝叶斯优化库
                try:
                    from skopt import BayesSearchCV
                    from skopt.space import Real, Integer, Categorical
                    
                    # 转换参数网格为skopt格式
                    skopt_space = {}
                    for param_name, param_values in param_grid.items():
                        if isinstance(param_values, list):
                            if all(isinstance(v, str) for v in param_values):
                                skopt_space[param_name] = Categorical(param_values)
                            elif all(isinstance(v, int) for v in param_values):
                                skopt_space[param_name] = Integer(min(param_values), max(param_values))
                            else:
                                skopt_space[param_name] = Real(min(param_values), max(param_values))
                        else:
                            skopt_space[param_name] = param_values
                    
                    tuner = BayesSearchCV(
                        model,
                        search_spaces=skopt_space,
                        n_iter=n_iter,
                        cv=5,
                        scoring='f1_macro',
                        n_jobs=-1,
                        verbose=1,
                        random_state=random_state,
                        refit=True
                    )
                except ImportError:
                    self.logger.warning("未安装skopt库，将回退到随机搜索")
                    from sklearn.model_selection import RandomizedSearchCV
                    tuner = RandomizedSearchCV(
                        model,
                        param_distributions=param_grid,
                        n_iter=n_iter,
                        cv=5,
                        scoring='f1_macro',
                        n_jobs=-1,
                        verbose=1,
                        random_state=random_state,
                        refit=True
                    )
            else:
                raise ValueError(f"无效的调优方法: {tuning_method}")
            
            # 训练模型
            tuner.fit(X, y)
            
            # 记录最佳参数和分数
            best_params = tuner.best_params_
            best_score = tuner.best_score_
            
            self.mlflow.log_params(best_params)
            self.mlflow.log_metrics({'best_cv_score': best_score})
            
            # 更新模型
            self.models[model_type] = tuner.best_estimator_
            self.best_model = tuner.best_estimator_
            
            self.logger.info(f"{model_type} 模型超参数调优完成，最佳CV分数: {best_score:.4f}")
            
            return {
                'best_params': best_params,
                'best_score': best_score,
                'cv_results': tuner.cv_results_,
                'tuning_method': tuning_method
            }
        
        except Exception as e:
            self.logger.error(f"超参数调优时出现错误: {e}")
            self.mlflow.end_run(status='FAILED')
            raise
        finally:
            self.mlflow.end_run()
    
    def _get_default_param_grid(self, model_type: str) -> Dict[str, Any]:
        """
        获取不同模型的默认参数网格
        :param model_type: 模型类型
        :return: 默认参数网格
        """
        default_param_grids = {
            'random_forest': {
                'n_estimators': [100, 200, 300, 500],
                'max_depth': [5, 10, 15, 20, None],
                'min_samples_split': [2, 5, 10],
                'min_samples_leaf': [1, 2, 4],
                'max_features': ['sqrt', 'log2', None],
                'bootstrap': [True, False]
            },
            'gradient_boosting': {
                'n_estimators': [100, 200, 300, 500],
                'learning_rate': [0.01, 0.05, 0.1, 0.2],
                'max_depth': [3, 5, 7, 10],
                'min_samples_split': [2, 5, 10],
                'min_samples_leaf': [1, 2, 4],
                'subsample': [0.7, 0.8, 0.9, 1.0],
                'max_features': ['sqrt', 'log2', None]
            },
            'decision_tree': {
                'max_depth': [3, 5, 7, 10, None],
                'min_samples_split': [2, 5, 10],
                'min_samples_leaf': [1, 2, 4],
                'max_features': ['sqrt', 'log2', None],
                'criterion': ['gini', 'entropy', 'log_loss']
            },
            'adaboost': {
                'n_estimators': [50, 100, 200, 300],
                'learning_rate': [0.01, 0.05, 0.1, 0.2],
                'algorithm': ['SAMME', 'SAMME.R']
            },
            'svm': {
                'C': [0.1, 1, 10, 100],
                'kernel': ['linear', 'rbf', 'poly'],
                'gamma': ['scale', 'auto'],
                'degree': [2, 3, 4]  # 仅对poly kernel有效
            },
            'logistic_regression': {
                'C': [0.1, 1, 10, 100],
                'penalty': ['l1', 'l2', 'elasticnet', None],
                'solver': ['liblinear', 'lbfgs', 'newton-cg', 'sag', 'saga'],
                'l1_ratio': [0.0, 0.25, 0.5, 0.75, 1.0]  # 仅对elasticnet有效
            },
            'mlp': {
                'hidden_layer_sizes': [(50,), (100,), (50, 50), (100, 50), (100, 100)],
                'activation': ['identity', 'logistic', 'tanh', 'relu'],
                'solver': ['lbfgs', 'sgd', 'adam'],
                'alpha': [0.0001, 0.001, 0.01],
                'learning_rate': ['constant', 'invscaling', 'adaptive'],
                'learning_rate_init': [0.001, 0.01, 0.1]
            }
        }
        
        return default_param_grids.get(model_type, {})
    
    def auto_tune_all_models(self, X: pd.DataFrame, y: pd.Series, tuning_method: str = 'random', 
                           n_iter: int = 50, model_types: List[str] = None) -> Dict[str, Any]:
        """
        自动调优所有模型
        :param X: 特征数据
        :param y: 目标数据
        :param tuning_method: 调优方法
        :param n_iter: 调优迭代次数
        :param model_types: 要调优的模型类型列表，None表示调优所有模型
        :return: 所有模型的调优结果
        """
        if model_types is None:
            model_types = list(self.models.keys())
        
        # 检查模型类型是否有效
        invalid_types = [mt for mt in model_types if mt not in self.models.keys()]
        if invalid_types:
            self.logger.warning(f"无效的模型类型: {invalid_types}，将被跳过")
            model_types = [mt for mt in model_types if mt in self.models.keys()]
        
        tuning_results = {}
        best_score = 0
        best_model_type = None
        
        for model_type in model_types:
            self.logger.info(f"开始自动调优 {model_type} 模型")
            
            # 获取默认参数网格
            param_grid = self._get_default_param_grid(model_type)
            
            # 进行超参数调优
            result = self.hyperparameter_tuning(
                X=X,
                y=y,
                model_type=model_type,
                param_grid=param_grid,
                tuning_method=tuning_method,
                n_iter=n_iter
            )
            
            # 保存结果
            tuning_results[model_type] = result
            
            # 更新最佳模型
            if result['best_score'] > best_score:
                best_score = result['best_score']
                best_model_type = model_type
            
            self.logger.info(f"{model_type} 模型自动调优完成，最佳CV分数: {result['best_score']:.4f}")
        
        # 记录最佳模型
        if best_model_type:
            self.logger.info(f"所有模型自动调优完成，最佳模型: {best_model_type}，最佳CV分数: {best_score:.4f}")
            self.best_model = self.models[best_model_type]
        
        return tuning_results
    
    def generate_tuning_report(self, tuning_results: Dict[str, Any]) -> str:
        """
        生成模型调优报告
        :param tuning_results: 调优结果
        :return: 调优报告
        """
        report = ["# 模型超参数调优报告"]
        report.append("")
        
        # 总体概览
        report.append("## 1. 总体概览")
        report.append(f"调优模型数量: {len(tuning_results)}")
        
        # 最佳模型
        best_model = max(tuning_results.items(), key=lambda x: x[1]['best_score'])
        report.append(f"最佳模型: {best_model[0]}")
        report.append(f"最佳CV分数: {best_model[1]['best_score']:.4f}")
        report.append("")
        
        # 模型调优对比
        report.append("## 2. 模型调优对比")
        report.append("| 模型 | 调优方法 | 最佳CV分数 |")
        report.append("|------|----------|------------|")
        
        for model_type, result in tuning_results.items():
            report.append(f"| {model_type} | {result['tuning_method']} | {result['best_score']:.4f} |")
        
        report.append("")
        
        # 详细调优信息
        report.append("## 3. 详细调优信息")
        
        for model_type, result in tuning_results.items():
            report.append(f"### {model_type} 模型")
            report.append("| 调优方法 | 最佳CV分数 | 最佳参数 |")
            report.append("|----------|------------|----------|")
            
            # 格式化最佳参数
            best_params_str = "\n".join([f"  - {k}: {v}" for k, v in result['best_params'].items()])
            report.append(f"| {result['tuning_method']} | {result['best_score']:.4f} | {best_params_str} |")
            report.append("")
        
        report.append(f"**报告生成时间**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return "\n".join(report)
    
    def explain_prediction(self, X: pd.DataFrame, model_type: str = None, method: str = "shap") -> Dict[str, Any]:
        """
        解释模型预测结果
        :param X: 特征数据
        :param model_type: 模型类型
        :param method: 解释方法 (shap, lime)
        :return: 预测解释
        """
        # 选择模型
        if model_type:
            model = self.models.get(model_type)
            if model is None:
                raise ValueError(f"模型 {model_type} 未训练")
        else:
            model = self.best_model
            if model is None:
                raise ValueError("没有训练好的最佳模型")
        
        # 根据选择的方法进行模型解释
        if method == "shap":
            return self._explain_with_shap(model, X)
        elif method == "lime":
            return self._explain_with_lime(model, X)
        else:
            raise ValueError(f"无效的解释方法: {method}")
    
    def _explain_with_shap(self, model, X: pd.DataFrame) -> Dict[str, Any]:
        """
        使用SHAP解释模型预测结果
        :param model: 模型对象
        :param X: 特征数据
        :return: SHAP解释结果
        """
        try:
            import shap
            
            # 创建SHAP解释器
            if hasattr(model, 'predict_proba'):
                # 对于分类模型，使用predict_proba
                explainer = shap.Explainer(model.predict_proba, X)
                shap_values = explainer(X)
            else:
                # 对于回归模型或其他模型，直接使用predict
                explainer = shap.Explainer(model, X)
                shap_values = explainer(X)
            
            # 计算特征贡献
            feature_contributions = {}
            for i, feature in enumerate(X.columns):
                if len(shap_values.shape) > 2:
                    # 对于多分类模型，取第一个类别的值
                    feature_contributions[feature] = float(shap_values.values[0][i][0])
                else:
                    feature_contributions[feature] = float(shap_values.values[0][i])
            
            # 生成SHAP可视化
            visualization_results = self._generate_shap_visualizations(model, X, explainer, shap_values)
            
            return {
                'method': 'shap',
                'feature_contributions': feature_contributions,
                'shap_values': shap_values.values.tolist(),
                'expected_value': float(shap_values.base_values[0][0] if isinstance(shap_values.base_values[0], list) else shap_values.base_values[0]),
                'visualizations': visualization_results,
                'success': True
            }
        
        except ImportError:
            self.logger.warning("SHAP库未安装，无法使用SHAP进行模型解释")
            return {
                'method': 'shap',
                'feature_contributions': {},
                'error': "SHAP库未安装",
                'success': False
            }
        except Exception as e:
            self.logger.error(f"使用SHAP解释模型失败: {e}")
            return {
                'method': 'shap',
                'feature_contributions': {},
                'error': str(e),
                'success': False
            }
    
    def _explain_with_lime(self, model, X: pd.DataFrame) -> Dict[str, Any]:
        """
        使用LIME解释模型预测结果
        :param model: 模型对象
        :param X: 特征数据
        :return: LIME解释结果
        """
        try:
            import lime
            import lime.lime_tabular
            
            # 创建LIME解释器
            explainer = lime.lime_tabular.LimeTabularExplainer(
                X.values,
                feature_names=X.columns.tolist(),
                class_names=['low_risk', 'medium_risk', 'high_risk'],
                discretize_continuous=True
            )
            
            # 选择第一个样本进行解释
            exp = explainer.explain_instance(
                X.iloc[0].values,
                model.predict_proba if hasattr(model, 'predict_proba') else model.predict,
                num_features=10
            )
            
            # 提取特征贡献
            feature_contributions = {}
            for feature, weight in exp.as_list():
                # 解析LIME生成的特征名称，提取原始特征名
                # LIME可能生成类似 "feature_name > 10" 的特征名
                for original_feature in X.columns:
                    if original_feature in feature:
                        feature_contributions[original_feature] = weight
                        break
            
            # 生成LIME可视化
            visualization_results = self._generate_lime_visualizations(exp)
            
            return {
                'method': 'lime',
                'feature_contributions': feature_contributions,
                'lime_explanation': exp.as_dict(),
                'visualizations': visualization_results,
                'success': True
            }
        
        except ImportError:
            self.logger.warning("LIME库未安装，无法使用LIME进行模型解释")
            return {
                'method': 'lime',
                'feature_contributions': {},
                'error': "LIME库未安装",
                'success': False
            }
        except Exception as e:
            self.logger.error(f"使用LIME解释模型失败: {e}")
            return {
                'method': 'lime',
                'feature_contributions': {},
                'error': str(e),
                'success': False
            }
    
    def _generate_shap_visualizations(self, model, X: pd.DataFrame, explainer, shap_values) -> Dict[str, str]:
        """
        生成SHAP可视化
        :param model: 模型对象
        :param X: 特征数据
        :param explainer: SHAP解释器
        :param shap_values: SHAP值
        :return: 可视化结果字典
        """
        import shap
        import io
        import base64
        from matplotlib import pyplot as plt
        
        visualizations = {}
        
        try:
            # 1. 力导向图 (Force Plot)
            force_plot_buffer = io.BytesIO()
            shap.force_plot(
                explainer.expected_value[0] if isinstance(explainer.expected_value, list) else explainer.expected_value,
                shap_values.values[0] if len(shap_values.shape) == 2 else shap_values.values[0][:, 0],
                X.iloc[0],
                show=False,
                matplotlib=True
            )
            plt.savefig(force_plot_buffer, format='png', bbox_inches='tight')
            force_plot_buffer.seek(0)
            visualizations['force_plot'] = base64.b64encode(force_plot_buffer.getvalue()).decode('utf-8')
            plt.close()
        except Exception as e:
            self.logger.warning(f"生成SHAP力导向图失败: {e}")
        
        try:
            # 2. 摘要图 (Summary Plot)
            summary_plot_buffer = io.BytesIO()
            shap.summary_plot(
                shap_values.values if len(shap_values.shape) == 2 else shap_values.values[:, :, 0],
                X,
                show=False
            )
            plt.savefig(summary_plot_buffer, format='png', bbox_inches='tight')
            summary_plot_buffer.seek(0)
            visualizations['summary_plot'] = base64.b64encode(summary_plot_buffer.getvalue()).decode('utf-8')
            plt.close()
        except Exception as e:
            self.logger.warning(f"生成SHAP摘要图失败: {e}")
        
        try:
            # 3. 依赖图 (Dependence Plot)
            if len(X.columns) > 0:
                # 选择最重要的特征生成依赖图
                dependence_plot_buffer = io.BytesIO()
                # 获取最重要的特征
                feature_importance = sorted(self.get_feature_importance().items(), key=lambda x: x[1], reverse=True)
                if feature_importance:
                    top_feature = feature_importance[0][0]
                    shap.dependence_plot(
                        top_feature,
                        shap_values.values if len(shap_values.shape) == 2 else shap_values.values[:, :, 0],
                        X,
                        show=False
                    )
                    plt.savefig(dependence_plot_buffer, format='png', bbox_inches='tight')
                    dependence_plot_buffer.seek(0)
                    visualizations['dependence_plot'] = base64.b64encode(dependence_plot_buffer.getvalue()).decode('utf-8')
                    plt.close()
        except Exception as e:
            self.logger.warning(f"生成SHAP依赖图失败: {e}")
        
        return visualizations
    
    def _generate_lime_visualizations(self, lime_exp) -> Dict[str, str]:
        """
        生成LIME可视化
        :param lime_exp: LIME解释对象
        :return: 可视化结果字典
        """
        import io
        import base64
        from matplotlib import pyplot as plt
        
        visualizations = {}
        
        try:
            # 生成LIME解释图
            lime_plot_buffer = io.BytesIO()
            lime_exp.as_pyplot_figure()
            plt.savefig(lime_plot_buffer, format='png', bbox_inches='tight')
            lime_plot_buffer.seek(0)
            visualizations['lime_plot'] = base64.b64encode(lime_plot_buffer.getvalue()).decode('utf-8')
            plt.close()
        except Exception as e:
            self.logger.warning(f"生成LIME可视化失败: {e}")
        
        return visualizations
    
    def generate_explanation_report(self, X: pd.DataFrame, y_true: pd.Series = None, y_pred: pd.Series = None, 
                                  model_type: str = None, method: str = "shap") -> str:
        """
        生成模型解释报告
        :param X: 特征数据
        :param y_true: 真实标签
        :param y_pred: 预测标签
        :param model_type: 模型类型
        :param method: 解释方法
        :return: 解释报告
        """
        # 获取模型
        if model_type:
            model = self.models.get(model_type)
            if model is None:
                raise ValueError(f"模型 {model_type} 未训练")
        else:
            model = self.best_model
            if model is None:
                raise ValueError("没有训练好的最佳模型")
        
        # 生成预测
        if y_pred is None:
            y_pred = model.predict(X)
        
        # 生成解释
        explanation = self.explain_prediction(X, model_type, method)
        
        # 生成报告
        report = ["# 模型解释报告"]
        report.append(f"**生成时间**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**模型类型**: {model_type or 'best_model'}")
        report.append(f"**解释方法**: {method}")
        report.append(f"**样本数量**: {len(X)}")
        report.append("")
        
        # 1. 解释方法概述
        report.append("## 1. 解释方法概述")
        if method == "shap":
            report.append("SHAP (SHapley Additive exPlanations) 是一种基于博弈论的模型可解释性方法，")
            report.append("它为每个特征分配一个公平的贡献值，表示该特征对模型预测结果的影响程度。")
        elif method == "lime":
            report.append("LIME (Local Interpretable Model-agnostic Explanations) 是一种局部可解释性方法，")
            report.append("它通过在局部邻域内训练一个简单模型来解释复杂模型的预测结果。")
        report.append("")
        
        # 2. 特征贡献分析
        report.append("## 2. 特征贡献分析")
        if explanation['success'] and explanation['feature_contributions']:
            feature_contributions = explanation['feature_contributions']
            sorted_features = sorted(feature_contributions.items(), key=lambda x: abs(x[1]), reverse=True)
            
            report.append("| 特征 | 贡献值 | 影响程度 |")
            report.append("|------|--------|----------|")
            
            for feature, contribution in sorted_features[:10]:  # 只显示前10个特征
                impact = "正影响" if contribution > 0 else "负影响"
                report.append(f"| {feature} | {contribution:.4f} | {impact} |")
        else:
            report.append("无法生成特征贡献分析")
        report.append("")
        
        # 3. 模型预测示例
        report.append("## 3. 模型预测示例")
        if y_true is not None and len(X) > 0:
            report.append("| 样本索引 | 真实标签 | 预测标签 |")
            report.append("|----------|----------|----------|")
            for i in range(min(5, len(X))):  # 只显示前5个样本
                report.append(f"| {i} | {y_true.iloc[i]} | {y_pred[i]} |")
        report.append("")
        
        # 4. 解释可视化
        report.append("## 4. 解释可视化")
        if explanation['success'] and 'visualizations' in explanation:
            visualizations = explanation['visualizations']
            for viz_name, viz_data in visualizations.items():
                report.append(f"### {viz_name.replace('_', ' ').title()}")
                report.append(f"![{viz_name}](data:image/png;base64,{viz_data})")
                report.append("")
        else:
            report.append("无法生成可视化")
        report.append("")
        
        # 5. 解释结论
        report.append("## 5. 解释结论")
        if explanation['success'] and explanation['feature_contributions']:
            feature_contributions = explanation['feature_contributions']
            top_feature = max(feature_contributions.items(), key=lambda x: abs(x[1]))
            report.append(f"1. 对模型预测影响最大的特征是 **{top_feature[0]}**，贡献值为 **{top_feature[1]:.4f}**")
            
            positive_features = [f for f, v in feature_contributions.items() if v > 0]
            negative_features = [f for f, v in feature_contributions.items() if v < 0]
            report.append(f"2. 共有 {len(positive_features)} 个特征对预测结果产生正影响，{len(negative_features)} 个特征产生负影响")
        else:
            report.append("无法生成解释结论")
        
        return "\n".join(report)
    
    def get_feature_importance_visualization(self, model_type: str = None) -> str:
        """
        获取特征重要性可视化
        :param model_type: 模型类型
        :return: 特征重要性可视化的base64编码
        """
        try:
            import io
            import base64
            import matplotlib.pyplot as plt
            
            # 获取特征重要性
            feature_importance = self.get_feature_importance(model_type)
            
            # 排序特征重要性
            sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
            features, importance = zip(*sorted_features) if sorted_features else ([], [])
            
            # 生成可视化
            buffer = io.BytesIO()
            plt.figure(figsize=(10, 6))
            plt.barh(range(len(features)), importance)
            plt.yticks(range(len(features)), features)
            plt.xlabel('重要性')
            plt.ylabel('特征')
            plt.title('特征重要性排序')
            plt.tight_layout()
            plt.savefig(buffer, format='png', bbox_inches='tight')
            buffer.seek(0)
            visualization = base64.b64encode(buffer.getvalue()).decode('utf-8')
            plt.close()
            
            return visualization
        except Exception as e:
            self.logger.error(f"生成特征重要性可视化失败: {e}")
            return ""