export function requireAuth(to, from, next) {
  const token = localStorage.getItem('token')
  const role = localStorage.getItem('role')
  
  if (!token) {
    next('/login')
    return
  }
  
  if (to.path.startsWith('/admin') && role !== 'admin') {
    next('/login')
    return
  }
  
  if (to.path.startsWith('/company') && role !== 'company') {
    next('/login')
    return
  }
  
  if (to.path.startsWith('/student') && role !== 'student') {
    next('/login')
    return
  }
  
  next()
}
