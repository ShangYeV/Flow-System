<!-- frontend/src/view/Dashboard.vue -->
<template>
    <div class="dashboard-container">
        <!-- 页面标题 -->
        <div class="page-header">
            <h1>个人现金流管理系统</h1>
        </div>

        <!-- 统计卡片区域 -->
        <div class="stats-cards">
            <el-row :gutter="20">
                <el-col :span="8">
                    <el-card shadow="hover" class="stat-card income-card">
                        <div class="card-content">
                            <div class="card-icon">
                                <i class="el-icon-money"></i>
                            </div>
                            <div class="card-info">
                                <div class="card-title">总收入</div>
                                <div class="card-value">
                                    ¥ {{ formatCurrency(totalIncome) }}
                                </div>
                                <div class="card-change">本月 +12.5%</div>
                            </div>
                        </div>
                    </el-card>
                </el-col>

                <el-col :span="8">
                    <el-card shadow="hover" class="stat-card expense-card">
                        <div class="card-content">
                            <div class="card-icon">
                                <i class="el-icon-shopping-cart-2"></i>
                            </div>
                            <div class="card-info">
                                <div class="card-title">总支出</div>
                                <div class="card-value">
                                    ¥ {{ formatCurrency(totalExpense) }}
                                </div>
                                <div class="card-change">本月 -8.3%</div>
                            </div>
                        </div>
                    </el-card>
                </el-col>

                <el-col :span="8">
                    <el-card shadow="hover" class="stat-card balance-card">
                        <div class="card-content">
                            <div class="card-icon">
                                <i class="el-icon-wallet"></i>
                            </div>
                            <div class="card-info">
                                <div class="card-title">当前结余</div>
                                <div class="card-value">
                                    ¥ {{ formatCurrency(currentBalance) }}
                                </div>
                                <div class="card-change">较上月 +¥1,200</div>
                            </div>
                        </div>
                    </el-card>
                </el-col>
            </el-row>
        </div>

        <div class="state-cards">
            <el-row :gutter="20">
                <el-col :span="8">
                    <el-card shadow="hover" class="stat-card income-card">
                        <div class="card-content">
                            <div class="card-icon">
                                <i class="el-icon-money"></i>
                            </div>
                            <div class="card-info">
                                <div class="card-title">月收入</div>
                                <div class="card-value">
                                    ¥ {{ formatCurrency(monthIncome) }}
                                </div>
                            </div>
                        </div>
                    </el-card>
                </el-col>

                <el-col :span="8">
                    <el-card shadow="hover" class="stat-card expense-card">
                        <div class="card-content">
                            <div class="card-icon">
                                <i class="el-icon-shopping-cart-2"></i>
                            </div>
                            <div class="card-info">
                                <div class="card-title">月支出</div>
                                <div class="card-value">
                                    ¥ {{ formatCurrency(monthExpense) }}
                                </div>
                            </div>
                        </div>
                    </el-card>
                </el-col>

                <el-col :span="8">
                    <el-card shadow="hover" class="stat-card balance-card">
                        <div class="card-content">
                            <div class="card-icon">
                                <i class="el-icon-wallet"></i>
                            </div>
                            <div class="card-info">
                                <div class="card-title">流动池</div>
                                <div class="card-value">
                                    ¥ {{ formatCurrency(liquidAsset) }}
                                </div>
                            </div>
                        </div>
                    </el-card>
                </el-col>
            </el-row>
        </div>

        <!-- 功能区域 -->
        <div>
            <!-- 月度收支趋势图 -->
            <el-col :span="24" , class="main-content">
                <el-card class="chart-section" shadow="hover">
                    <template #header>
                        <div class="card-header">
                            <span>月度收支趋势</span>
                            <el-select
                                v-model="chartMonthRange"
                                size="small"
                                style="width: 120px"
                            >
                                <el-option label="最近3个月" value="3" />
                                <el-option label="最近6个月" value="6" />
                                <el-option label="最近12个月" value="12" />
                            </el-select>
                        </div>
                    </template>
                    <div id="trend-chart" class="chart-container"></div>
                </el-card>
            </el-col>
        </div>

        <div>
            <el-col :span="24" class="main-content">
                <!-- 近期交易流水 -->
                <el-card class="recent-transactions" shadow="hover">
                    <template #header>
                        <div class="card-header">
                            <span>近期交易流水</span>
                            <el-button type="text" @click="viewAllTransactions"
                                >查看全部</el-button
                            >
                        </div>
                    </template>
                    <el-table
                        :data="recentTransactions"
                        style="width: 100%"
                        height="300"
                    >
                        <el-table-column prop="date" label="日期" width="200">
                            <template #default="scope">
                                {{ formatDate(scope.row.transaction_date) }}
                                <!-- {{ scope.row.date }} -->
                            </template>
                        </el-table-column>
                        <el-table-column prop="type" label="类型" width="80">
                            <template #default="scope">
                                <el-tag
                                    :type="
                                        scope.row.transaction_type === '收入'
                                            ? 'success'
                                            : 'danger'
                                    "
                                    size="small"
                                >
                                    {{ scope.row.transaction_type }}
                                </el-tag>
                            </template>
                        </el-table-column>
                        <el-table-column
                            prop="category"
                            label="类别"
                            width="100"
                        />
                        <el-table-column
                            prop="counterparty"
                            label="对方/商家"
                        />
                        <el-table-column
                            prop="amount"
                            label="金额"
                            align="right"
                            width="120"
                        >
                            <template #default="scope">
                                <span
                                    :class="
                                        scope.row.transaction_type === '收入'
                                            ? 'income-amount'
                                            : 'expense-amount'
                                    "
                                >
                                    {{
                                        scope.row.transaction_type === '收入'
                                            ? '+'
                                            : '-'
                                    }}¥{{ formatCurrency(scope.row.amount) }}
                                </span>
                            </template>
                        </el-table-column>
                    </el-table>
                </el-card>
            </el-col>
        </div>

        <div>
            <el-col :span="24" class="main-content">
                <!-- 支出类别饼图 -->
                <el-card class="chart-section" shadow="hover">
                    <template #header>
                        <div class="card-header">
                            <span>支出类别分布</span>
                            <el-date-picker
                                v-model="startDate"
                                type="date"
                                placeholder="开始月份"
                                size="small"
                                style="width: 240px"
                            />
                            <span class="el-date-text">至</span>
                            <el-date-picker
                                v-model="endDate"
                                type="date"
                                placeholder="结束月份"
                                size="small"
                                style="width: 240px"
                            />
                        </div>
                    </template>
                    <div id="category-chart" class="chart-container"></div>
                </el-card>
            </el-col>
        </div>

        <div>
            <!-- 文件上传 -->

            <!-- 托入文件函数，将最后制作 -->
            <el-col :span="24" , class="main-content">
                <!-- 文件上传区域 -->
                <el-card class="upload-section" shadow="hover">
                    <template #header>
                        <div class="card-header">
                            <span>导入Excel流水</span>
                            <el-button
                                type="primary"
                                size="small"
                                @click="showUploadDialog = true"
                            >
                                <i class="el-icon-upload"></i> 上传文件
                            </el-button>
                        </div>
                    </template>
                    <div class="upload-tips">
                        <p>支持格式：.xls, .xlsx</p>
                        <p>将Excel文件拖到此处，或点击上传</p>
                        <p class="small-text">系统将自动解析交易记录并分类</p>
                    </div>
                </el-card>
            </el-col>
        </div>

        <!-- 文件上传对话框 -->
        <el-dialog
            v-model="showUploadDialog"
            title="上传Excel文件"
            width="500px"
            :before-close="handleCloseUploadDialog"
        >
            <div class="upload-dialog-content">
                <el-upload
                    class="upload-demo"
                    drag
                    action="#"
                    :auto-upload="false"
                    :on-change="handleFileChange"
                    :show-file-list="true"
                    accept=".xls,.xlsx"
                >
                    <i class="el-icon-upload"></i>
                    <div class="el-upload__text">
                        将文件拖到此处，或<em>点击上传</em>
                    </div>
                    <template #tip>
                        <div class="el-upload__tip">
                            只能上传 .xls 或 .xlsx 格式的Excel文件，且不超过10MB
                        </div>
                    </template>
                </el-upload>

                <div class="upload-actions" v-if="selectedFile">
                    <p>已选择文件: {{ selectedFile.name }}</p>
                    <el-button
                        type="primary"
                        @click="handleUpload"
                        :loading="uploading"
                    >
                        {{ uploading ? '处理中...' : '开始导入' }}
                    </el-button>
                </div>
            </div>
        </el-dialog>
    </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import {
    fetchStatistics,
    fetchTransactions,
    fetchChartData,
    uploadFile
} from '@/utils/api'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'

// 响应式状态
const totalIncome = ref(0)
const totalExpense = ref(0)
const currentBalance = ref(0)
const monthIncome = ref(0)
const monthExpense = ref(0)
const liquidAsset = ref(0)
const transactionCount = ref(0)
const recentTransactions = ref([])
const chartMonthRange = ref(3)
const startDate = ref('')
const endDate = ref('')
const statisticsDateRange = ref([])
const showUploadDialog = ref(false)
const selectedFile = ref(null)
const uploading = ref(false)
let trendChart = null
let categoryChart = null

const loadRealData = async () => {
    try {
        // 1. 加载统计数据
        const stats = await fetchStatistics()
        totalIncome.value = stats.total_income || 0
        totalExpense.value = stats.total_expense || 0
        currentBalance.value = stats.current_balance || 0
        monthIncome.value = stats.month_income || 0
        monthExpense.value = stats.month_expense || 0
        liquidAsset.value = stats.liquid_asset || 0

        // 2. 加载交易记录
        const transactions = await fetchTransactions({ limit: 10 })
        recentTransactions.value = transactions.transactions || []

        // 3. 加载图表数据
        const trendData = await fetchChartData('trend', {
            months: chartMonthRange.value
        })
        updateTrendChart(trendData)

        const categoryData = await fetchChartData('category', {
            transaction_type: '支出'
        })
        updateCategoryChart(categoryData)
    } catch (error) {
        console.error('加载数据失败:', error)
        ElMessage.error('无法加载数据，请检查后端连接')
    }
}

// 工具函数
const formatCurrency = (value) => {
    return Number(value).toLocaleString('zh-CN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    })
}

const formatDate = (dateString) => {
    const date = new Date(dateString)
    return `${date.getFullYear()}_${date.getMonth() + 1}_${date.getDate()}`
}

// 图表初始化
const initTrendChart = () => {
    const chartDom = document.getElementById('trend-chart')
    if (!chartDom) return

    trendChart = echarts.init(chartDom)

    const option = {
        tooltip: {
            trigger: 'axis',
            formatter: '{b}<br/>{a0}: ¥{c0}<br/>{a1}: ¥{c1}'
        },
        legend: {
            data: ['收入', '支出']
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            boundaryGap: false,
            data: ['10月', '11月', '12月', '1月', '2月', '3月']
        },
        yAxis: {
            type: 'value',
            axisLabel: {
                formatter: '¥{value}'
            }
        },
        series: [
            {
                name: '收入',
                type: 'line',
                smooth: true,
                data: [12000, 15000, 18000, 22000, 19000, 24000],
                itemStyle: { color: '#67C23A' },
                lineStyle: { color: '#67C23A' }
            },
            {
                name: '支出',
                type: 'line',
                smooth: true,
                data: [8000, 9500, 12000, 15000, 11000, 13000],
                itemStyle: { color: '#F56C6C' },
                lineStyle: { color: '#F56C6C' }
            }
        ]
    }

    trendChart.setOption(option)
}

// 更新图表
const updateTrendChart = (data) => {
    if (!data) {
        console.warn('趋势图表未初始化')
        return
    }

    const option = {
        tooltip: {
            trigger: 'axis',
            // formatter: '{b}<br/>{a0}: ¥{c0}<br/>{a1}: ¥{c1}'
            formatter: function (params) {
                let result = params[0].name + '<br/>'
                params.forEach((param) => {
                    result += `${param.seriesName}: ¥${formatCurrency(
                        param.value
                    )}<br/>`
                })
                return result
            }
        },
        legend: {
            data: ['收入', '支出']
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            boundaryGap: false,
            data: data.period_labels || []
        },
        yAxis: {
            type: 'value',
            axisLabel: {
                formatter: '¥{value}'
            }
        },
        series: [
            {
                name: '收入',
                type: 'line',
                smooth: true,
                data: data.income_series || [],
                itemStyle: { color: '#67C23A' },
                lineStyle: { color: '#67C23A' }
            },
            {
                name: '支出',
                type: 'line',
                smooth: true,
                data: data.expense_series || [],
                itemStyle: { color: '#F56C6C' },
                lineStyle: { color: '#F56C6C' }
            }
        ]
    }

    trendChart.setOption(option)
}

const initCategoryChart = () => {
    const chartDom = document.getElementById('category-chart')
    if (!chartDom) return

    categoryChart = echarts.init(chartDom)

    const option = {
        tooltip: {
            trigger: 'item',
            formatter: '{a} <br/>{b}: ¥{c} ({d}%)'
        },
        legend: {
            orient: 'vertical',
            right: 10,
            top: 'center',
            data: [
                '餐饮',
                '住房',
                '交通',
                '衣物',
                '医疗',
                '计算机',
                '娱乐',
                '其他'
            ]
        },
        series: [
            {
                name: '支出类别',
                type: 'pie',
                radius: ['40%', '70%'],
                center: ['35%', '50%'],
                avoidLabelOverlap: false,
                itemStyle: {
                    borderRadius: 10,
                    borderColor: '#fff',
                    borderWidth: 2
                },
                label: {
                    show: false,
                    position: 'center'
                },
                emphasis: {
                    label: {
                        show: true,
                        fontSize: '16',
                        fontWeight: 'bold'
                    }
                },
                labelLine: {
                    show: false
                },
                data: [
                    { value: 3500, name: '餐饮' },
                    { value: 6000, name: '住房' },
                    { value: 1500, name: '交通' },
                    { value: 1500, name: '衣物' },
                    { value: 1500, name: '医疗' },
                    { value: 1500, name: '计算机' },
                    { value: 1200, name: '娱乐' },
                    { value: 2500, name: '其他' }
                ],
                color: [
                    '#5470c6',
                    '#91cc75',
                    '#fac858',
                    '#ee6666',
                    '#73c0de',
                    '#3ba272',
                    '#FFA07A',
                    '#FFFFE0'
                ]
            }
        ]
    }

    categoryChart.setOption(option)
}

const updateCategoryChart = (data) => {
    if (!data) {
        console.warn('饼图未初始化')
        return
    }

    console.log(data.categories)
    console.log(data.amounts)
    console.log(data.counts)

    const option = {
        tooltip: {
            trigger: 'item',
            // formatter: '{a} <br/>{b}: ¥{c} ({d}%)'
            formatter: function (params) {
                const value = params.value || 0
                const percent = params.percent || 0
                return `${params.name}<br/>金额：￥${formatCurrency(
                    value
                )}（${percent.toFixed(2)}%）`
            }
        },
        legend: {
            orient: 'vertical',
            right: 10,
            top: 'center',
            type: 'scroll',
            data: data.categories || []
        },
        series: [
            {
                name: '支出类别',
                type: 'pie',
                radius: ['40%', '70%'],
                center: ['35%', '50%'],
                avoidLabelOverlap: false,
                itemStyle: {
                    borderRadius: 10,
                    borderColor: '#fff',
                    borderWidth: 2
                },
                label: {
                    show: false,
                    position: 'center'
                },
                emphasis: {
                    label: {
                        show: true,
                        fontSize: '16',
                        fontWeight: 'bold'
                    }
                },
                labelLine: {
                    show: false
                },
                data: (data.categories || []).map((category, index) => ({
                    name: category,
                    value: data.amounts?.[index] || 0
                })),
                color: [
                    '#5470c6',
                    '#91cc75',
                    '#fac858',
                    '#ee6666',
                    '#73c0de',
                    '#3ba272',
                    '#FFA07A',
                    '#FFFFE0',
                    '#9A32CD',
                    '#FF4500',
                    '#7CFC00',
                    '#FFD700'
                ]
            }
        ]
    }

    categoryChart.setOption(option)
}

// 文件上传处理
const handleFileChange = (file) => {
    selectedFile.value = file.raw
    console.log('选中文件:', file.name)
}

const handleUpload = async () => {
    if (!selectedFile.value) {
        ElMessage.warning('请先选择文件')
        return
    }

    uploading.value = true

    try {
        // 1. 上传文件到后端
        const uploadResponse = await uploadFile(selectedFile.value)
        const { task_id } = uploadResponse.data

        ElMessage.success('文件上传成功，正在处理数据...')

        // 2. 轮询任务状态
        const checkStatus = async () => {
            const resp = await fetch('/api/upload/tasks/' + task_id)
            return resp.json()
        }

        let taskStatus
        while (true) {
            taskStatus = await checkStatus()
            if (
                taskStatus.status === 'completed' ||
                taskStatus.status === 'failed' ||
                taskStatus.status === 'partial'
            ) {
                break
            }
            await new Promise((resolve) => setTimeout(resolve, 1000))
        }

        uploading.value = false
        showUploadDialog.value = false
        selectedFile.value = null

        // 3. 显示实际导入结果
        if (taskStatus.status === 'completed') {
            ElMessage.success(
                '数据导入完成！新增' + taskStatus.success_records + '条记录'
            )
        } else if (taskStatus.status === 'partial') {
            ElMessage.warning(
                '数据导入完成，成功' +
                    taskStatus.success_records +
                    '条，失败' +
                    taskStatus.failed_records +
                    '条'
            )
        } else {
            ElMessage.error(
                '数据导入失败：' + (taskStatus.errors?.[0] || '未知错误')
            )
        }

        // 4. 刷新仪表盘数据
        await loadRealData()
    } catch (error) {
        uploading.value = false
        ElMessage.error('上传失败：' + (error.message || '未知错误'))
    }
}

const handleCloseUploadDialog = (done) => {
    if (selectedFile.value && !uploading.value) {
        ElMessageBox.confirm('确定要取消上传吗？', '提示', {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
        })
            .then(() => {
                selectedFile.value = null
                done()
            })
            .catch(() => {})
    } else {
        done()
    }
}

const viewAllTransactions = () => {
    ElMessage.info('查看全部交易功能开发中...')
}

// 生命周期
onMounted(() => {
    loadRealData()

    // 初始化图表
    setTimeout(() => {
        initTrendChart()
        initCategoryChart()
    }, 100)

    // 监听窗口大小变化，重新渲染图表
    window.addEventListener('resize', () => {
        if (trendChart) trendChart.resize()
        if (categoryChart) categoryChart.resize()
    })
})

onBeforeUnmount(() => {
    // 清理图表实例
    if (trendChart) {
        trendChart.dispose()
        trendChart = null
    }
    if (categoryChart) {
        categoryChart.dispose()
        categoryChart = null
    }

    // 移除事件监听
    window.removeEventListener('resize', () => {})
})

// 监听筛选条件变化
watch(chartMonthRange, () => {
    if (trendChart) {
        // 这里应该根据筛选条件重新加载数据
        console.log('图表时间范围变化:', chartMonthRange.value)
    }
})
</script>

<style scoped>
.dashboard-container {
    padding: 20px;
    background-color: #f5f7fa;
    min-height: 100vh;
}

.page-header {
    margin-bottom: 30px;
}

.page-header h1 {
    margin: 0;
    color: #303133;
    font-size: 28px;
    font-weight: 600;
}

.page-header .subtitle {
    margin: 8px 0 0;
    color: #909399;
    font-size: 16px;
}

.stats-cards {
    margin-bottom: 30px;
}

.stat-card {
    height: 120px;
    border-radius: 12px;
    border: none;
}

.card-content {
    display: flex;
    align-items: center;
    height: 100%;
}

.card-icon {
    width: 60px;
    height: 60px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-right: 20px;
    font-size: 28px;
    color: white;
}

.income-card .card-icon {
    background: linear-gradient(135deg, #67c23a, #85ce61);
}

.expense-card .card-icon {
    background: linear-gradient(135deg, #f56c6c, #f78989);
}

.balance-card .card-icon {
    background: linear-gradient(135deg, #409eff, #66b1ff);
}

.card-info {
    flex: 1;
}

.card-title {
    font-size: 14px;
    color: #909399;
    margin-bottom: 8px;
}

.card-value {
    font-size: 24px;
    font-weight: 600;
    color: #303133;
    margin-bottom: 4px;
}

.card-change {
    font-size: 12px;
    color: #67c23a;
}

.expense-card .card-change {
    color: #f56c6c;
}

.main-content {
    margin-top: 20px;
}

.upload-section,
.recent-transactions,
.chart-section {
    margin-bottom: 20px;
    border-radius: 12px;
    border: none;
}

.card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.upload-tips {
    text-align: center;
    padding: 40px 20px;
    color: #909399;
}

.upload-tips p {
    margin: 8px 0;
}

.upload-tips .small-text {
    font-size: 12px;
    color: #c0c4cc;
}

.chart-container {
    height: 300px;
    width: 100%;
}

.upload-dialog-content {
    padding: 10px;
}

.upload-actions {
    margin-top: 20px;
    text-align: center;
}

.upload-actions p {
    margin-bottom: 15px;
    color: #606266;
}

.income-amount {
    color: #67c23a;
    font-weight: 500;
}

.expense-amount {
    color: #f56c6c;
    font-weight: 500;
}

.el-date-text {
    font-size: var(--el-font-size-small);
    margin: 0 8px;
    color: var(--el-text-color-regular);
    align-self: center;
}

:deep(.el-table) {
    border-radius: 8px;
}

:deep(.el-table th) {
    background-color: #fafafa;
    font-weight: 600;
}

:deep(.el-card__header) {
    border-bottom: 1px solid #ebeef5;
    padding: 18px 20px;
}
</style>


