import pandas as pd
import xlrd
import openpyxl

from app.services import ExcelParser


parser = ExcelParser()

# 1. 验证文件格式
validation = parser.validate_file_format('2026-3-1.xlsx')
print(validation)
assert validation['is_valid'] == True

# 2. 解析文件
transactions, warnings = parser.parse('2026-3-1.xlsx')

# 3. 验证解析结果
assert len(transactions) > 0
assert all('transaction_date' in t for t in transactions)
assert all('amount' in t for t in transactions)
assert all('category' in t for t in transactions)

# 4. 验证摘要
summary = parser.get_summary(transactions)
assert summary['total_transactions'] == len(transactions)
assert summary['total_income'] >= 0
assert summary['total_expense'] >= 0
