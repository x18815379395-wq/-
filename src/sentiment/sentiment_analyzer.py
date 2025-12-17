"""
情感分析模块
负责从新闻API获取相关新闻并进行情感分析
"""

import logging
from typing import Dict, Any, List
from transformers import pipeline
from newsapi import NewsApiClient
import pandas as pd
from datetime import datetime, timedelta


class SentimentAnalyzer:
    """
    情感分析器
    负责从新闻API获取相关新闻并进行情感分析
    """
    def __init__(self, config: Dict[str, Any]):
        """
        初始化情感分析器
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.logger.info("情感分析器初始化完成")
        
        # 初始化情感分析模型
        self.sentiment_model = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")
        
        # 初始化新闻API客户端
        self.news_api_key = config.get("news_api_key")
        self.news_api = NewsApiClient(api_key=self.news_api_key) if self.news_api_key else None
    
    def get_news(self, company_name: str, days: int = 30, page_size: int = 20) -> List[Dict[str, Any]]:
        """
        获取与公司相关的新闻
        :param company_name: 公司名称
        :param days: 过去多少天的新闻
        :param page_size: 获取的新闻数量
        :return: 新闻列表
        """
        if not self.news_api:
            self.logger.error("未配置NewsAPI密钥")
            return []
        
        if not company_name or not isinstance(company_name, str):
            self.logger.error("无效的公司名称")
            return []
        
        try:
            # 计算开始日期
            from_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            to_date = datetime.now().strftime("%Y-%m-%d")
            
            # 获取新闻
            articles = self.news_api.get_everything(
                q=company_name,
                language="zh",
                from_param=from_date,
                to=to_date,
                sort_by="publishedAt",
                page_size=page_size
            )
            
            if articles.get("status") != "ok":
                self.logger.error(f"获取新闻失败: {articles.get('message')}")
                return []
            
            # 处理新闻数据
            news_list = []
            for article in articles.get("articles", []):
                news_item = {
                    "title": article.get("title"),
                    "description": article.get("description"),
                    "content": article.get("content"),
                    "url": article.get("url"),
                    "published_at": article.get("publishedAt"),
                    "source": article.get("source", {}).get("name")
                }
                news_list.append(news_item)
            
            self.logger.info(f"成功获取{len(news_list)}条关于{company_name}的新闻")
            return news_list
        except Exception as e:
            self.logger.error(f"获取新闻失败: {e}")
            return []
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        对文本进行情感分析
        :param text: 要分析的文本
        :return: 情感分析结果
        """
        try:
            if not text or not isinstance(text, str):
                self.logger.error("无效的文本输入")
                return {"label": "NEUTRAL", "score": 0.0}
            
            # 限制文本长度
            text = text[:512] if len(text) > 512 else text
            
            # 进行情感分析
            result = self.sentiment_model(text)[0]
            
            # 转换为更友好的标签
            label_mapping = {
                "POSITIVE": "积极",
                "NEGATIVE": "消极",
                "NEUTRAL": "中性"
            }
            result["label"] = label_mapping.get(result["label"], result["label"])
            
            return result
        except Exception as e:
            self.logger.error(f"情感分析失败: {e}")
            return {"label": "中性", "score": 0.0}
    
    def analyze_news_sentiment(self, news_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        分析新闻列表的情感
        :param news_list: 新闻列表
        :return: 带有情感分析结果的新闻列表
        """
        analyzed_news = []
        
        for news in news_list:
            try:
                # 合并标题和描述进行情感分析
                text = f"{news.get('title', '')} {news.get('description', '')}"
                sentiment = self.analyze_sentiment(text)
                
                # 添加情感分析结果到新闻中
                news_with_sentiment = news.copy()
                news_with_sentiment["sentiment"] = sentiment["label"]
                news_with_sentiment["sentiment_score"] = sentiment["score"]
                analyzed_news.append(news_with_sentiment)
            except Exception as e:
                self.logger.warning(f"分析新闻情感失败: {e}")
                # 跳过失败的新闻
                continue
        
        self.logger.info(f"成功分析{len(analyzed_news)}条新闻的情感")
        return analyzed_news
    
    def generate_sentiment_report(self, analyzed_news: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        生成情感分析报告
        :param analyzed_news: 带有情感分析结果的新闻列表
        :return: 情感分析报告
        """
        if not analyzed_news:
            self.logger.error("没有可分析的新闻数据")
            return {}
        
        # 创建DataFrame进行分析
        df = pd.DataFrame(analyzed_news)
        
        # 计算总体情感分布
        sentiment_distribution = df["sentiment"].value_counts().to_dict()
        
        # 计算平均情感分数
        avg_sentiment_score = df["sentiment_score"].mean()
        
        # 计算各情感类别的平均分数
        sentiment_scores = df.groupby("sentiment")["sentiment_score"].mean().to_dict()
        
        # 获取最新的几条新闻
        latest_news = df.nlargest(5, "published_at").to_dict("records")
        
        # 获取最积极和最消极的新闻
        positive_news = df[df["sentiment"] == "积极"].nlargest(3, "sentiment_score").to_dict("records")
        negative_news = df[df["sentiment"] == "消极"].nlargest(3, "sentiment_score").to_dict("records")
        
        # 生成情感趋势
        df["published_date"] = pd.to_datetime(df["published_at"]).dt.date
        sentiment_trend = df.groupby(["published_date", "sentiment"]).size().unstack(fill_value=0).reset_index()
        sentiment_trend = sentiment_trend.sort_values("published_date")
        sentiment_trend_dict = sentiment_trend.to_dict("records")
        
        # 构建报告
        report = {
            "total_news": len(analyzed_news),
            "sentiment_distribution": sentiment_distribution,
            "average_sentiment_score": avg_sentiment_score,
            "sentiment_scores": sentiment_scores,
            "latest_news": latest_news,
            "positive_news": positive_news,
            "negative_news": negative_news,
            "sentiment_trend": sentiment_trend_dict
        }
        
        self.logger.info("情感分析报告生成完成")
        return report
    
    def get_company_sentiment(self, company_name: str, days: int = 30) -> Dict[str, Any]:
        """
        获取公司的情感分析结果
        :param company_name: 公司名称
        :param days: 过去多少天的新闻
        :return: 情感分析结果
        """
        # 获取新闻
        news_list = self.get_news(company_name, days)
        
        if not news_list:
            self.logger.error(f"无法获取{company_name}的新闻")
            return {
                "company_name": company_name,
                "sentiment_summary": "中性",
                "sentiment_score": 0.0,
                "news_count": 0
            }
        
        # 分析新闻情感
        analyzed_news = self.analyze_news_sentiment(news_list)
        
        if not analyzed_news:
            self.logger.error(f"无法分析{company_name}的新闻情感")
            return {
                "company_name": company_name,
                "sentiment_summary": "中性",
                "sentiment_score": 0.0,
                "news_count": len(news_list)
            }
        
        # 生成情感报告
        report = self.generate_sentiment_report(analyzed_news)
        
        # 确定总体情感
        sentiment_distribution = report.get("sentiment_distribution", {})
        if not sentiment_distribution:
            sentiment_summary = "中性"
        else:
            max_sentiment = max(sentiment_distribution, key=sentiment_distribution.get)
            sentiment_summary = max_sentiment
        
        # 构建总结结果
        result = {
            "company_name": company_name,
            "sentiment_summary": sentiment_summary,
            "sentiment_score": report.get("average_sentiment_score", 0.0),
            "news_count": len(analyzed_news),
            "sentiment_distribution": sentiment_distribution,
            "sentiment_report": report
        }
        
        return result
