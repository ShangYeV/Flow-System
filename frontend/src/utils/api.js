// src/utils/api.js
import axios from 'axios'

// 自动检测环境
const getBaseURL = () => {
  // 如果是开发环境且不是Docker容器
  if (process.env.NODE_ENV === 'development' && window.location.hostname === 'localhost') {
    return 'http://localhost:8000'
  }
  // 生产环境（Docker容器内）
  return process.env.VUE_APP_API_URL || 'http://localhost:8000'
}

// 创建API实例
const apiClient = axios.create({
  baseURL: getBaseURL(),
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  }
})

// 请求拦截器
apiClient.interceptors.request.use(
  config => {
    // 可以在这里添加token等
    console.log(`请求: ${config.method.toUpperCase()} ${config.url}`)
    return config
  },
  error => {
    console.error('请求错误:', error)
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  response => {
    console.log(`响应: ${response.status} ${response.config.url}`)
    return response
  },
  error => {
    console.error('响应错误:', error.message)
    if (error.response) {
      console.error('状态码:', error.response.status)
      console.error('响应数据:', error.response.data)
    }
    return Promise.reject(error)
  }
)

// 上传文件函数
export const uploadFile = async (file) => {
  const formData = new FormData()
  formData.append('file', file)
  
  return await axios.post(
    process.env.VUE_APP_UPLOAD_URL || `${getBaseURL()}/api/upload`,
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data'
      },
      timeout: 60000  // 上传文件需要更长时间
    }
  )
}

// 通用请求函数
export const fetchData = async (endpoint, params = {}) => {
  const response = await apiClient.get(endpoint, { params })
  return response.data
}

// 获取统计数据
export const fetchStatistics = async (startDate, endDate) => {
  const params = {}
  if (startDate) params.start_date = startDate
  if (endDate) params.end_date = endDate
  return await fetchData('/api/statistics', params)
}

// 获取交易记录
export const fetchTransactions = async (filters = {}) => {
  return await fetchData('/api/transactions', filters)
}

// 获取图表数据
export const fetchChartData = async (type, params = {}) => {
  if (type === 'trend') {
    return await fetchData('/api/charts/trend', params)
  } else if (type === 'category') {
    return await fetchData('/api/charts/category', params)
  }
  throw new Error(`未知的图表类型: ${type}`)
}
