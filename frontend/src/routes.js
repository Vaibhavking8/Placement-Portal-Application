import AppLogin from './components/AppLogin.vue'
import AppRegister from './components/AppRegister.vue'
import AdminDashboard from './components/AdminDashboard.vue'
import CompanyDashboard from './components/CompanyDashboard.vue'
import StudentDashboard from './components/StudentDashboard.vue'

export default [
	{path: '/', component: AppLogin},
	{path: '/login', component: AppLogin},
	{path: '/register', component: AppRegister},
	{path: '/admin/dashboard', component: AdminDashboard},
	{path: '/company/dashboard', component: CompanyDashboard},
	{path: '/student/dashboard', component: StudentDashboard}
]   