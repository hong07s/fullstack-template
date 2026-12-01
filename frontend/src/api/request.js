/**
 * 统一的请求入口
 * 所有页面都用 request，不再各自写后端地址
 *
 * - baseURL 只在这里出现一次，换地址只改这一行
 * - 请求拦截器自动带上 token
 * - 响应拦截器处理 401：清凭证并回登录页
 */
import axios from 'axios'

const request = axios.create({
  baseURL: 'http://127.0.0.1:8000'
})

// 发请求前：如果本地有 token，就放进 Authorization 头
request.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = 'Bearer ' + token
  }
  return config
})

// 收到响应后：401 表示未登录或凭证失效
request.interceptors.response.use(
  response => response,
  error => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export default request
