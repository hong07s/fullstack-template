/**
 * 登录凭证工具
 * 登录成功后保存 token，之后所有 axios 请求自动带上 Authorization 头
 */
import axios from 'axios'

const KEY = 'token'

export function setToken(token) {
  localStorage.setItem(KEY, token)
  axios.defaults.headers.common['Authorization'] = 'Bearer ' + token
}

export function clearToken() {
  localStorage.removeItem(KEY)
  delete axios.defaults.headers.common['Authorization']
}

export function getToken() {
  return localStorage.getItem(KEY)
}

export function isLoggedIn() {
  return !!getToken()
}

/** 页面刷新后，把已保存的 token 重新挂到 axios 上 */
export function restoreToken() {
  const token = getToken()
  if (token) {
    axios.defaults.headers.common['Authorization'] = 'Bearer ' + token
  }
}
