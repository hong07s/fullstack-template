/**
 * 登录凭证的存取
 * 只负责 localStorage，请求头由 api/request.js 的拦截器统一添加
 */
const KEY = 'token'

export function setToken(token) {
  localStorage.setItem(KEY, token)
}

export function clearToken() {
  localStorage.removeItem(KEY)
}

export function getToken() {
  return localStorage.getItem(KEY)
}

export function isLoggedIn() {
  return !!getToken()
}
