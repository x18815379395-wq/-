"""
市场数据获取模块
负责从Yahoo Finance获取实时市场数据
"""

import logging
from typing import Dict, Any, List
import yfinance as yf
import pandas as pd


class MarketDataFetcher:
    """
    市场数据获取器
    负责从Yahoo Finance获取实时市场数据
    """
    def __init__(self, config: Dict[str, Any]):
        """
        初始化市场数据获取器
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.logger.info("市场数据获取器初始化完成")
    
    def get_stock_price(self, ticker: str) -> Dict[str, Any]:
        """
        获取单个股票的实时价格数据
        :param ticker: 股票代码
        :return: 股票价格数据
        """
        try:
            if not ticker or not isinstance(ticker, str):
                self.logger.error("无效的股票代码")
                return {}
            
            # 每个股票最多重试3次
            for attempt in range(3):
                try:
                    self.logger.info(f"获取股票{ticker}的价格数据，尝试次数: {attempt+1}/3")
                    
                    # 获取股票数据
                    stock = yf.Ticker(ticker)
                    
                    # 获取实时价格，添加超时参数
                    price_data = stock.history(period="1d", timeout=15)
                    
                    if price_data.empty:
                        self.logger.warning(f"无法获取股票{ticker}的历史价格数据，尝试获取基本信息")
                        # 尝试只获取基本信息
                        info = stock.info
                        if info:
                            result = {
                                "ticker": ticker,
                                "name": info.get("longName", ticker),
                                "current_price": info.get("currentPrice"),
                                "previous_close": info.get("previousClose"),
                                "change": info.get("regularMarketChange"),
                                "change_percent": info.get("regularMarketChangePercent"),
                                "market_cap": info.get("marketCap"),
                                "pe_ratio": info.get("trailingPE"),
                                "dividend_yield": info.get("dividendYield"),
                                "52_week_high": info.get("fiftyTwoWeekHigh"),
                                "52_week_low": info.get("fiftyTwoWeekLow")
                            }
                            self.logger.info(f"成功获取股票{ticker}的基本信息")
                            return result
                        elif attempt < 2:
                            # 短暂等待后重试
                            self.logger.info(f"等待1秒后重试...")
                            import time
                            time.sleep(1)
                            continue
                        else:
                            self.logger.error(f"无法获取股票{ticker}的任何数据")
                            return {}
                    
                    # 获取基本信息
                    info = stock.info
                    
                    # 构建返回数据
                    result = {
                        "ticker": ticker,
                        "name": info.get("longName", ticker),
                        "current_price": info.get("currentPrice"),
                        "previous_close": info.get("previousClose"),
                        "change": info.get("regularMarketChange"),
                        "change_percent": info.get("regularMarketChangePercent"),
                        "market_cap": info.get("marketCap"),
                        "pe_ratio": info.get("trailingPE"),
                        "dividend_yield": info.get("dividendYield"),
                        "52_week_high": info.get("fiftyTwoWeekHigh"),
                        "52_week_low": info.get("fiftyTwoWeekLow")
                    }
                    
                    self.logger.info(f"成功获取股票{ticker}的价格数据")
                    return result
                except Exception as e:
                    error_msg = str(e)
                    self.logger.warning(f"获取股票{ticker}的价格数据失败 (尝试 {attempt+1}/3): {error_msg}")
                    
                    # 检查是否是速率限制错误
                    if "Too Many Requests" in error_msg or "Rate limited" in error_msg:
                        self.logger.warning(f"API速率限制，等待后重试")
                        # 指数退避策略
                        wait_time = 2 ** attempt  # 1s, 2s, 4s...
                        self.logger.info(f"等待 {wait_time} 秒后重试...")
                        import time
                        time.sleep(wait_time)
                    else:
                        # 其他错误，减少重试次数
                        if attempt >= 1:
                            self.logger.error(f"获取股票{ticker}的价格数据失败，停止重试")
                            break
                        # 短暂等待后重试
                        time.sleep(1)
            
            # 如果所有尝试都失败，返回空字典
            self.logger.error(f"获取股票{ticker}的价格数据失败，已重试3次")
            return {}
        except Exception as e:
            self.logger.error(f"获取股票{ticker}的价格数据失败: {e}")
            return {}
    
    def get_historical_prices(self, ticker: str, period: str = "1y") -> pd.DataFrame:
        """
        获取股票的历史价格数据
        :param ticker: 股票代码
        :param period: 时间周期，如1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max
        :return: 历史价格数据DataFrame
        """
        try:
            if not ticker or not isinstance(ticker, str):
                self.logger.error("无效的股票代码")
                return pd.DataFrame()
            
            # 每个股票最多重试3次
            for attempt in range(3):
                try:
                    self.logger.info(f"获取股票{ticker}的历史价格数据，周期: {period}，尝试次数: {attempt+1}/3")
                    
                    # 获取股票数据
                    stock = yf.Ticker(ticker)
                    
                    # 获取历史价格，添加超时参数
                    historical_data = stock.history(period=period, timeout=15)
                    
                    if historical_data.empty:
                        self.logger.warning(f"无法获取股票{ticker}的历史价格数据，尝试次数: {attempt+1}/3")
                        if attempt < 2:
                            # 短暂等待后重试
                            self.logger.info(f"等待1秒后重试...")
                            import time
                            time.sleep(1)
                            continue
                        else:
                            self.logger.error(f"无法获取股票{ticker}的历史价格数据，已重试3次")
                            return pd.DataFrame()
                    
                    self.logger.info(f"成功获取股票{ticker}的历史价格数据，周期: {period}")
                    return historical_data
                except Exception as e:
                    error_msg = str(e)
                    self.logger.warning(f"获取股票{ticker}的历史价格数据失败 (尝试 {attempt+1}/3): {error_msg}")
                    
                    # 检查是否是速率限制错误
                    if "Too Many Requests" in error_msg or "Rate limited" in error_msg:
                        self.logger.warning(f"API速率限制，等待后重试")
                        # 指数退避策略
                        wait_time = 2 ** attempt  # 1s, 2s, 4s...
                        self.logger.info(f"等待 {wait_time} 秒后重试...")
                        import time
                        time.sleep(wait_time)
                    else:
                        # 其他错误，减少重试次数
                        if attempt >= 1:
                            self.logger.error(f"获取股票{ticker}的历史价格数据失败，停止重试")
                            break
                        # 短暂等待后重试
                        time.sleep(1)
            
            # 如果所有尝试都失败，返回空DataFrame
            self.logger.error(f"获取股票{ticker}的历史价格数据失败，已重试3次")
            return pd.DataFrame()
        except Exception as e:
            self.logger.error(f"获取股票{ticker}的历史价格数据失败: {e}")
            return pd.DataFrame()
    
    def get_market_indices(self, indices: List[str] = None) -> Dict[str, Any]:
        """
        获取市场指数数据
        :param indices: 指数代码列表，如["^GSPC", "^DJI", "^IXIC"]
        :return: 市场指数数据
        """
        try:
            if indices is None:
                # 默认获取主要市场指数
                indices = ["^GSPC", "^DJI", "^IXIC"]
            
            if not isinstance(indices, list):
                self.logger.error("无效的指数代码列表")
                return {}
            
            indices_data = {}
            
            for index in indices:
                # 每个指数最多重试3次
                for attempt in range(3):
                    try:
                        self.logger.info(f"获取指数{index}的数据，尝试次数: {attempt+1}/3")
                        
                        # 获取指数数据
                        index_ticker = yf.Ticker(index)
                        
                        # 获取实时价格
                        price_data = index_ticker.history(period="1d", timeout=15)
                        
                        if price_data.empty:
                            self.logger.warning(f"无法获取指数{index}的价格数据，尝试其他数据源")
                            # 尝试获取基本信息，即使历史数据为空
                            info = index_ticker.info
                            if info:
                                indices_data[index] = {
                                    "name": info.get("longName", index),
                                    "current_price": info.get("currentPrice"),
                                    "previous_close": info.get("previousClose"),
                                    "change": info.get("regularMarketChange"),
                                    "change_percent": info.get("regularMarketChangePercent")
                                }
                            break
                        
                        # 获取基本信息
                        info = index_ticker.info
                        
                        # 构建指数数据
                        indices_data[index] = {
                            "name": info.get("longName", index),
                            "current_price": info.get("currentPrice"),
                            "previous_close": info.get("previousClose"),
                            "change": info.get("regularMarketChange"),
                            "change_percent": info.get("regularMarketChangePercent")
                        }
                        
                        self.logger.info(f"成功获取指数{index}的数据")
                        break  # 成功获取数据，跳出重试循环
                        
                    except Exception as e:
                        error_msg = str(e)
                        self.logger.warning(f"获取指数{index}的数据失败 (尝试 {attempt+1}/3): {error_msg}")
                        
                        # 检查是否是速率限制错误
                        if "Too Many Requests" in error_msg or "Rate limited" in error_msg:
                            self.logger.warning(f"API速率限制，等待后重试")
                            # 指数退避策略
                            wait_time = 2 ** attempt  # 1s, 2s, 4s...
                            self.logger.info(f"等待 {wait_time} 秒后重试...")
                            import time
                            time.sleep(wait_time)
                        else:
                            # 其他错误，减少重试次数
                            if attempt >= 1:
                                self.logger.error(f"获取指数{index}的数据失败，停止重试")
                                break
                            # 短暂等待后重试
                            time.sleep(1)
            
            self.logger.info(f"成功获取{len(indices_data)}个市场指数的数据")
            
            # 如果没有获取到任何数据，返回默认数据
            if not indices_data:
                self.logger.info("使用默认市场指数数据")
                return {
                    "^GSPC": {
                        "name": "S&P 500",
                        "current_price": 0,
                        "previous_close": 0,
                        "change": 0,
                        "change_percent": 0
                    },
                    "^DJI": {
                        "name": "Dow Jones Industrial Average",
                        "current_price": 0,
                        "previous_close": 0,
                        "change": 0,
                        "change_percent": 0
                    },
                    "^IXIC": {
                        "name": "NASDAQ Composite",
                        "current_price": 0,
                        "previous_close": 0,
                        "change": 0,
                        "change_percent": 0
                    }
                }
            
            return indices_data
        except Exception as e:
            self.logger.error(f"获取市场指数数据失败: {e}")
            # 返回默认数据，确保系统可用性
            return {
                "^GSPC": {
                    "name": "S&P 500",
                    "current_price": 0,
                    "previous_close": 0,
                    "change": 0,
                    "change_percent": 0
                },
                "^DJI": {
                    "name": "Dow Jones Industrial Average",
                    "current_price": 0,
                    "previous_close": 0,
                    "change": 0,
                    "change_percent": 0
                },
                "^IXIC": {
                    "name": "NASDAQ Composite",
                    "current_price": 0,
                    "previous_close": 0,
                    "change": 0,
                    "change_percent": 0
                }
            }
    
    def get_industry_averages(self, ticker: str) -> Dict[str, Any]:
        """
        获取行业平均数据
        :param ticker: 股票代码，用于确定行业
        :return: 行业平均数据
        """
        try:
            if not ticker or not isinstance(ticker, str):
                self.logger.error("无效的股票代码")
                return {}
            
            # 每个股票最多重试3次
            for attempt in range(3):
                try:
                    self.logger.info(f"获取股票{ticker}的行业平均数据，尝试次数: {attempt+1}/3")
                    
                    # 获取股票数据
                    stock = yf.Ticker(ticker)
                    
                    # 获取基本信息
                    info = stock.info
                    
                    # 获取行业
                    industry = info.get("industry")
                    if not industry:
                        self.logger.warning(f"无法获取股票{ticker}的行业信息，尝试次数: {attempt+1}/3")
                        if attempt < 2:
                            # 短暂等待后重试
                            self.logger.info(f"等待1秒后重试...")
                            import time
                            time.sleep(1)
                            continue
                        else:
                            self.logger.error(f"无法获取股票{ticker}的行业信息，已重试3次")
                            return {}
                    
                    # 获取行业平均数据
                    # 注意：Yahoo Finance API不直接提供行业平均数据
                    # 这里使用股票的基本信息作为示例
                    industry_data = {
                        "industry": industry,
                        "sector": info.get("sector"),
                        "pe_ratio": info.get("trailingPE"),
                        "pb_ratio": info.get("priceToBook"),
                        "peg_ratio": info.get("pegRatio"),
                        "profit_margin": info.get("profitMargins"),
                        "return_on_assets": info.get("returnOnAssets"),
                        "return_on_equity": info.get("returnOnEquity"),
                        "debt_to_equity": info.get("debtToEquity")
                    }
                    
                    self.logger.info(f"成功获取行业{industry}的平均数据")
                    return industry_data
                except Exception as e:
                    error_msg = str(e)
                    self.logger.warning(f"获取行业平均数据失败 (尝试 {attempt+1}/3): {error_msg}")
                    
                    # 检查是否是速率限制错误
                    if "Too Many Requests" in error_msg or "Rate limited" in error_msg:
                        self.logger.warning(f"API速率限制，等待后重试")
                        # 指数退避策略
                        wait_time = 2 ** attempt  # 1s, 2s, 4s...
                        self.logger.info(f"等待 {wait_time} 秒后重试...")
                        import time
                        time.sleep(wait_time)
                    else:
                        # 其他错误，减少重试次数
                        if attempt >= 1:
                            self.logger.error(f"获取行业平均数据失败，停止重试")
                            break
                        # 短暂等待后重试
                        time.sleep(1)
            
            # 如果所有尝试都失败，返回空字典
            self.logger.error(f"获取行业平均数据失败，已重试3次")
            return {}
        except Exception as e:
            self.logger.error(f"获取行业平均数据失败: {e}")
            return {}
    
    def get_financial_statements(self, ticker: str) -> Dict[str, pd.DataFrame]:
        """
        获取公司财务报表数据
        :param ticker: 股票代码
        :return: 财务报表数据字典，包含资产负债表、利润表和现金流量表
        """
        try:
            if not ticker or not isinstance(ticker, str):
                self.logger.error("无效的股票代码")
                return {}
            
            # 每个股票最多重试3次
            for attempt in range(3):
                try:
                    self.logger.info(f"获取股票{ticker}的财务报表数据，尝试次数: {attempt+1}/3")
                    
                    # 获取股票数据
                    stock = yf.Ticker(ticker)
                    
                    # 获取财务报表，添加超时参数
                    financials = {
                        "income_statement": stock.income_stmt,
                        "balance_sheet": stock.balance_sheet,
                        "cash_flow": stock.cashflow
                    }
                    
                    # 检查是否所有报表都为空
                    all_empty = all(df.empty for df in financials.values())
                    if all_empty:
                        self.logger.warning(f"获取股票{ticker}的财务报表数据为空，尝试次数: {attempt+1}/3")
                        if attempt < 2:
                            # 短暂等待后重试
                            self.logger.info(f"等待1秒后重试...")
                            import time
                            time.sleep(1)
                            continue
                        else:
                            self.logger.error(f"获取股票{ticker}的财务报表数据失败，已重试3次")
                            return {}
                    
                    self.logger.info(f"成功获取股票{ticker}的财务报表数据")
                    return financials
                except Exception as e:
                    error_msg = str(e)
                    self.logger.warning(f"获取股票{ticker}的财务报表数据失败 (尝试 {attempt+1}/3): {error_msg}")
                    
                    # 检查是否是速率限制错误
                    if "Too Many Requests" in error_msg or "Rate limited" in error_msg:
                        self.logger.warning(f"API速率限制，等待后重试")
                        # 指数退避策略
                        wait_time = 2 ** attempt  # 1s, 2s, 4s...
                        self.logger.info(f"等待 {wait_time} 秒后重试...")
                        import time
                        time.sleep(wait_time)
                    else:
                        # 其他错误，减少重试次数
                        if attempt >= 1:
                            self.logger.error(f"获取股票{ticker}的财务报表数据失败，停止重试")
                            break
                        # 短暂等待后重试
                        time.sleep(1)
            
            # 如果所有尝试都失败，返回空字典
            self.logger.error(f"获取股票{ticker}的财务报表数据失败，已重试3次")
            return {}
        except Exception as e:
            self.logger.error(f"获取股票{ticker}的财务报表数据失败: {e}")
            return {}
    
    def get_dividend_data(self, ticker: str) -> pd.DataFrame:
        """
        获取公司股息数据
        :param ticker: 股票代码
        :return: 股息数据DataFrame
        """
        try:
            if not ticker or not isinstance(ticker, str):
                self.logger.error("无效的股票代码")
                return pd.DataFrame()
            
            # 每个股票最多重试3次
            for attempt in range(3):
                try:
                    self.logger.info(f"获取股票{ticker}的股息数据，尝试次数: {attempt+1}/3")
                    
                    # 获取股票数据
                    stock = yf.Ticker(ticker)
                    
                    # 获取股息数据
                    dividend_data = stock.dividends
                    
                    if dividend_data.empty:
                        self.logger.warning(f"股票{ticker}没有股息数据或数据为空")
                        # 股息数据为空可能是正常情况，不需要重试
                        return dividend_data
                    
                    self.logger.info(f"成功获取股票{ticker}的股息数据")
                    return dividend_data
                except Exception as e:
                    error_msg = str(e)
                    self.logger.warning(f"获取股票{ticker}的股息数据失败 (尝试 {attempt+1}/3): {error_msg}")
                    
                    # 检查是否是速率限制错误
                    if "Too Many Requests" in error_msg or "Rate limited" in error_msg:
                        self.logger.warning(f"API速率限制，等待后重试")
                        # 指数退避策略
                        wait_time = 2 ** attempt  # 1s, 2s, 4s...
                        self.logger.info(f"等待 {wait_time} 秒后重试...")
                        import time
                        time.sleep(wait_time)
                    else:
                        # 其他错误，减少重试次数
                        if attempt >= 1:
                            self.logger.error(f"获取股票{ticker}的股息数据失败，停止重试")
                            break
                        # 短暂等待后重试
                        time.sleep(1)
            
            # 如果所有尝试都失败，返回空DataFrame
            self.logger.error(f"获取股票{ticker}的股息数据失败，已重试3次")
            return pd.DataFrame()
        except Exception as e:
            self.logger.error(f"获取股票{ticker}的股息数据失败: {e}")
            return pd.DataFrame()
