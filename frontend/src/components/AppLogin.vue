<template>
  <div class="container vh-100 d-flex justify-content-center align-items-center">
    <div class="col-md-4">
      <div class="card shadow">
        <div class="card-body">
          <h4 class="text-center mb-4">Placement Portal Login</h4>

          <div v-if="error" class="alert alert-danger">{{ error }}</div>

          <form @submit.prevent="login">
            <div class="mb-3">
              <label class="form-label">Email</label>
              <input type="email" class="form-control" v-model="email" required />
            </div>

            <div class="mb-3">
              <label class="form-label">Password</label>
              <input type="password" class="form-control" v-model="password" required />
            </div>

            <button type="submit" class="btn btn-primary w-100" :disabled="loading">
              {{ loading ? 'Logging in...' : 'Login' }}
            </button>
          </form>

          <div class="text-center mt-3">
            <span>New user?</span>
            <router-link to="/register" class="ms-1">Register</router-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import api from '../api'

export default {
  data() {
    return {
      email: '',
      password: '',
      error: '',
      loading: false
    }
  },
  methods: {
    async login() {
      this.error = ''
      this.loading = true
      
      try {
        const response = await api.post('/api/login', {
          email: this.email,
          password: this.password
        })
        
        localStorage.setItem('token', response.data.token)
        localStorage.setItem('role', response.data.role)
        localStorage.setItem('userId', response.data.id)
        
        if (response.data.role === 'admin') {
          this.$router.push('/admin/dashboard')
        } else if (response.data.role === 'company') {
          this.$router.push('/company/dashboard')
        } else if (response.data.role === 'student') {
          this.$router.push('/student/dashboard')
        }
      } catch (err) {
        this.error = err.response?.data?.error || 'Login failed'
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.btn{
  background-image: url(https://www.w3schools.com/bootstrap5/paris.jpg);
  background-color: red;
  color: aqua;
}
.container{
  background-image: url(https://www.w3schools.com/bootstrap5/sanfran.jpg);
  background-repeat: no-repeat;
  background-position: center;
  background-size: 100% 100%;
}
</style>
