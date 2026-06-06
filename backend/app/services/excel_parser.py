import pandas as pd
from datetime import datetime, date
from typing import List, Dict, Any, Optional, Tuple
import re

from app import log
from app.schemas.transaction import TransactionType

logger = log.getLogger(__name__)


class ExcelParser:
    """解析银行流水Excel文件（支持农商行、支付宝、微信等导出格式）"""

    # 基于实际Excel表头进行精准映射
    COLUMN_MAPPING = {
        '交易日期': 'date',
        '交易时间': 'time',
        '交易网点': 'branch',
        '交易网点名称': 'branch_name',
        '收入': 'income_amount',
        '支出': 'expense_amount',
        '账户余额': 'balance',
        '对方户名': 'counterparty_name',
        '对方账号': 'counterparty_account',
        '摘要': 'description',
        '用途': 'purpose',
        '渠道': 'channel',
    }

    # 渠道类型映射到分类
    CHANNEL_CATEGORY_MAPPING = {
        'IW': '线上消费',  # 网上支付
        'ET': '工资收入',  # 代发工资
        '中国银联': '银行卡交易',
        '汇入': '转账收入',
        '转出': '转账支出',
        '利息': '利息收入',
        '移动前台系统（丰收互联）': '银行转账',
        '线上充值': '充值',
        '线上退款': '退款',
        '线上投资': '投资',
    }

    # 从摘要/用途推断分类的关键词
    CATEGORY_KEYWORDS = {
        '餐饮': ['吃饭', '外卖', '面馆', '拉面', '贡茶', '奶茶', '咖啡', '餐厅', '美食', '餐饮', '肯德基', '麦当劳', '火锅', '烧烤'],
        '购物': ['购物', '淘宝', '天猫', '京东', '商城', '商品', '购买', '消费', '商户', '旗舰店', '超市', '便利店'],
        '交通': ['交通', '打车', '公交', '地铁', '出行', '车费', '高德', '哈啰', '停车', '停车场', '单车'],
        '通信': ['联通', '移动', '电信', '话费', '套餐', '充值'],
        '医疗': ['医院', '医疗', '药品', '药店', '诊所', '健康'],
        '娱乐': ['娱乐', '游戏', '腾讯', '网易', '电影', '音乐', '视频', '会员', '订阅', '直播'],
        '住房': ['房租', '房贷', '物业', '水电', '燃气', '住房'],
        '工资': ['工资', '薪资', '薪金', '薪水', '发薪', '奖金'],
        '转账': ['转账', '转入', '转出', '汇款', '收款', '付款'],
        '投资': ['理财', '基金', '股票', '投资', '证券', '保险'],
        '教育': ['教育', '培训', '学习', '课程', '学费', '教材'],
    }

    @staticmethod
    def parse(file_path: str, batch_id: Optional[str] = None) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        解析银行流水Excel文件

        文件格式特征：
        1. 有独立的"收入"和"支出"两列
        2. 包含交易详情：对方户名、账号、摘要、渠道等
        3. 每行要么是收入，要么是支出

        Args:
            file_path: Excel文件路径
            batch_id: 导入批次号（可选）

        Returns:
            Tuple[有效记录列表, 警告信息列表]
        """
        warnings = []
        try:
            # 使用pandas读取Excel
            df = pd.read_excel(file_path, engine='openpyxl')
            logger.info(f"成功读取Excel文件，形状: {df.shape}")

            # 记录原始列名
            original_columns = list(df.columns)
            logger.debug(f"原始列名: {original_columns}")

            # 检查必要列
            required_columns = ['交易日期', '收入', '支出']
            missing_columns = [
                col for col in required_columns if col not in df.columns]

            if missing_columns:
                error_msg = f"Excel文件缺少必要列: {missing_columns}"
                logger.error(error_msg)
                raise ValueError(error_msg)

            # 标准化列名
            df.rename(columns=ExcelParser.COLUMN_MAPPING, inplace=True)
            logger.debug(f"标准化后列名: {list(df.columns)}")

            # 预处理数据
            df = ExcelParser._preprocess_data(df)

            transactions = []
            warnings = []

            for idx, row in df.iterrows():
                try:
                    transaction = ExcelParser._parse_row(row, batch_id)
                    if transaction:
                        transactions.append(transaction)
                except Exception as e:
                    warnings.append({
                        'row': idx + 2,  # Excel行号（标题行+1）
                        'error': str(e),
                        'data': row.to_dict()
                    })
                    logger.warning(f"解析第{idx+2}行失败: {e}")

            logger.info(f"解析完成，共{len(transactions)}条有效记录，{len(warnings)}条警告")
            return transactions, warnings

        except Exception as e:
            logger.error(f"解析Excel文件失败: {str(e)}", exc_info=True)
            raise ValueError(f"文件解析错误: {str(e)}")

    @staticmethod
    def _preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
        """数据预处理"""
        # 1. 处理日期时间
        if 'date' in df.columns:
            # 如果date列是datetime类型，提取日期部分
            if pd.api.types.is_datetime64_any_dtype(df['date']):
                df['date'] = df['date'].dt.date
            else:
                # 尝试转换为日期
                df['date'] = pd.to_datetime(
                    df['date'], errors='coerce').dt.date

        # 2. 处理金额（去除千分位逗号）
        for col in ['income_amount', 'expense_amount', 'balance']:
            if col in df.columns:
                df[col] = df[col].apply(ExcelParser._clean_amount)

        # 3. 处理文本字段，去除空格
        for col in df.columns:
            if df[col].dtype == 'object':  # 文本类型
                df[col] = df[col].astype(str).str.strip()

        # 4. 填充NaN值为空字符串
        df = df.fillna('')

        return df

    @staticmethod
    def _clean_amount(value) -> float:
        """清理金额字符串，转换为浮点数"""
        if pd.isna(value) or value == '':
            return 0.0

        try:
            # 转换为字符串，去除千分位逗号和货币符号
            str_value = str(value)
            str_value = str_value.replace(',', '').replace(
                '¥', '').replace('￥', '').strip()

            # 转换为浮点数
            return float(str_value)
        except (ValueError, TypeError):
            return 0.0

    @staticmethod
    def _parse_row(row: pd.Series, batch_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """解析单行数据"""
        try:
            # 1. 解析日期
            transaction_date = ExcelParser._parse_date(row.get('date'))
            if not transaction_date:
                logger.warning(f"日期解析失败: {row.get('date')}")
                return None

            # 2. 解析金额和交易类型
            income = float(row.get('income_amount', 0) or 0)
            expense = float(row.get('expense_amount', 0) or 0)

            if income > 0 and expense == 0:
                transaction_type = TransactionType.INCOME
                amount = income
            elif expense > 0 and income == 0:
                transaction_type = TransactionType.EXPENSE
                amount = expense
            elif income > 0 and expense > 0:
                # 极少情况：既有收入又有支出，记录警告
                logger.warning(f"行既有收入又有支出: 收入={income}, 支出={expense}")
                # 默认记为支出
                transaction_type = TransactionType.EXPENSE
                amount = expense
            else:
                # 金额为0，跳过
                logger.debug(f"跳过金额为0的行: 收入={income}, 支出={expense}")
                return None

            if amount <= 0:
                return None

            # 3. 解析分类
            category = ExcelParser._infer_category(row, transaction_type)

            # 4. 解析对方信息
            counterparty = str(row.get('counterparty_name', '')).strip()
            if not counterparty:
                # 从摘要中提取对方信息
                counterparty = ExcelParser._extract_counterparty_from_description(
                    str(row.get('description', ''))
                )

            # 5. 构建结果
            result = {
                'transaction_date': transaction_date,
                'transaction_type': transaction_type,
                'amount': round(amount, 2),  # 保留两位小数
                'category': category,
                'counterparty': counterparty,
                'description': ExcelParser._build_description(row),

                # 额外信息
                'branch': str(row.get('branch', '')).strip(),
                'branch_name': str(row.get('branch_name', '')).strip(),
                'counterparty_account': str(row.get('counterparty_account', '')).strip(),
                'channel': str(row.get('channel', '')).strip(),
                'purpose': str(row.get('purpose', '')).strip(),
                'balance': float(row.get('balance', 0) or 0),
            }

            # 6. 添加导入批次号
            if batch_id:
                result['import_batch'] = batch_id

            return result

        except Exception as e:
            logger.error(f"解析行数据失败: {row.to_dict()}, 错误: {e}")
            raise

    @staticmethod
    def _parse_date(date_val) -> Optional[date]:
        """解析日期"""
        if pd.isna(date_val) or date_val == '':
            return None

        try:
            if isinstance(date_val, date):
                return date_val
            elif isinstance(date_val, datetime):
                return date_val.date()
            elif isinstance(date_val, str):
                # 尝试多种格式
                for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%Y年%m月%d日']:
                    try:
                        return datetime.strptime(date_val.strip(), fmt).date()
                    except ValueError:
                        continue

                # 尝试pandas解析
                parsed = pd.to_datetime(date_val, errors='coerce')
                if pd.notna(parsed):
                    return parsed.date()
        except Exception as e:
            logger.debug(f"日期解析失败: {date_val}, 错误: {e}")

        return None

    @staticmethod
    def _infer_category(row: pd.Series, transaction_type: TransactionType) -> str:
        """推断分类"""
        # 1. 从渠道推断
        channel = str(row.get('channel', '')).strip()
        if channel in ExcelParser.CHANNEL_CATEGORY_MAPPING:
            return ExcelParser.CHANNEL_CATEGORY_MAPPING[channel]

        # 2. 从摘要/用途关键词推断
        description = str(row.get('description', '')).lower()
        purpose = str(row.get('purpose', '')).lower()

        combined_text = f"{description} {purpose}"

        for category, keywords in ExcelParser.CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in combined_text:
                    return category

        # 3. 从对方名称推断
        counterparty = str(row.get('counterparty_name', '')).lower()
        for category, keywords in ExcelParser.CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in counterparty:
                    return category

        # 4. 默认分类
        if transaction_type == TransactionType.INCOME:
            return "其他收入"
        else:
            return "其他支出"

    @staticmethod
    def _extract_counterparty_from_description(description: str) -> str:
        """从摘要中提取对方信息"""
        if not description:
            return ""

        # 常见模式：支付宝消费_XXX，财付通消费_XXX
        patterns = [
            r'支付宝消费_(.+)',
            r'财付通消费_(.+)',
            r'京东支付消费_(.+)',
            r'美团消费_(.+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, description)
            if match:
                return match.group(1).strip()

        return ""

    @staticmethod
    def _build_description(row: pd.Series) -> str:
        """构建描述信息"""
        parts = []

        description = str(row.get('description', '')).strip()
        if description:
            parts.append(description)

        purpose = str(row.get('purpose', '')).strip()
        if purpose and purpose != description:
            parts.append(purpose)

        channel = str(row.get('channel', '')).strip()
        if channel:
            parts.append(f"[渠道: {channel}]")

        return " | ".join(parts) if parts else ""

    @staticmethod
    def validate_file_format(file_path: str) -> Dict[str, Any]:
        """验证文件格式是否符合预期"""
        try:
            df = pd.read_excel(file_path, engine='openpyxl', nrows=5)

            result = {
                'is_valid': True,
                'file_path': file_path,
                'columns': list(df.columns),
                'sample_count': len(df),
                'warnings': [],
                'suggestions': []
            }

            # 检查必要列
            required = ['交易日期', '收入', '支出']
            missing = [col for col in required if col not in df.columns]

            if missing:
                result['is_valid'] = False
                result['error'] = f"缺少必要列: {missing}"
                return result

            # 检查数据样例
            sample_records = []
            for idx, row in df.head(3).iterrows():
                sample = {
                    'date': str(row.get('交易日期', '')),
                    'income': str(row.get('收入', '')),
                    'expense': str(row.get('支出', '')),
                    'counterparty': str(row.get('对方户名', ''))
                }
                sample_records.append(sample)

            result['samples'] = sample_records

            # 提供解析建议
            income_rows = len(df[df['收入'] > 0])
            expense_rows = len(df[df['支出'] > 0])

            result['statistics'] = {
                'total_rows': len(df),
                'income_rows': income_rows,
                'expense_rows': expense_rows,
                'estimated_transactions': income_rows + expense_rows
            }

            return result

        except Exception as e:
            return {
                'is_valid': False,
                'error': str(e),
                'file_path': file_path
            }

    @staticmethod
    def get_summary(transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """获取解析结果摘要"""
        if not transactions:
            return {}

        total_income = sum(
            t['amount'] for t in transactions if t['transaction_type'] == TransactionType.INCOME)
        total_expense = sum(
            t['amount'] for t in transactions if t['transaction_type'] == TransactionType.EXPENSE)

        # 按分类统计
        categories = {}
        for t in transactions:
            cat = t['category']
            if cat not in categories:
                categories[cat] = {'income': 0, 'expense': 0, 'count': 0}

            if t['transaction_type'] == TransactionType.INCOME:
                categories[cat]['income'] += t['amount']
            else:
                categories[cat]['expense'] += t['amount']
            categories[cat]['count'] += 1

        # 日期范围
        dates = [t['transaction_date']
                 for t in transactions if t.get('transaction_date')]
        min_date = min(dates) if dates else None
        max_date = max(dates) if dates else None

        return {
            'total_transactions': len(transactions),
            'income_transactions': len([t for t in transactions if t['transaction_type'] == TransactionType.INCOME]),
            'expense_transactions': len([t for t in transactions if t['transaction_type'] == TransactionType.EXPENSE]),
            'total_income': round(total_income, 2),
            'total_expense': round(total_expense, 2),
            'net_flow': round(total_income - total_expense, 2),
            'date_range': {
                'start': min_date.strftime('%Y-%m-%d') if min_date else None,
                'end': max_date.strftime('%Y-%m-%d') if max_date else None
            },
            'categories': categories
        }
