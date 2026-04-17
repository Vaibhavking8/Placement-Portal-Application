<template>
  <div class="container vh-100 d-flex justify-content-center align-items-center">
    <div class="col-md-6">
      <div class="card shadow">
        <div class="card-body">
          <h4 class="text-center mb-4">Register</h4>

          <div v-if="error" class="alert alert-danger">{{ error }}</div>
          <div v-if="success" class="alert alert-success">{{ success }}</div>

          <form @submit.prevent="register">
            <div class="mb-3">
              <label class="form-label">Register as</label>
              <select class="form-select" v-model="role" required>
                <option value="student">Student</option>
                <option value="company">Company</option>
              </select>
            </div>

            <div v-if="role === 'student'">
              <div class="mb-3">
                <label class="form-label">Full Name</label>
                <input type="text" class="form-control" v-model="form.name" required />
              </div>
              <div class="mb-3">
                <label class="form-label">Roll Number</label>
                <input type="text" class="form-control" v-model="form.roll_number" />
              </div>
              <div class="mb-3">
                <label class="form-label">Course</label>
                <input type="text" class="form-control" v-model="form.course" />
              </div>
              <div class="mb-3">
                <label class="form-label">CGPA</label>
                <input type="number" step="0.01" class="form-control" v-model="form.cgpa" />
              </div>
              <div class="mb-3">
                <label class="form-label">Phone</label>
                <input type="text" class="form-control" v-model="form.phone" />
              </div>
            </div>

            <div v-if="role === 'company'">
              <div class="mb-3">
                <label class="form-label">Company Name</label>
                <input type="text" class="form-control" v-model="form.company_name" required />
              </div>
              <div class="mb-3">
                <label class="form-label">HR Contact</label>
                <input type="text" class="form-control" v-model="form.hr_contact" />
              </div>
              <div class="mb-3">
                <label class="form-label">Website</label>
                <input type="url" class="form-control" v-model="form.website" />
              </div>
            </div>

            <div class="mb-3">
              <label class="form-label">Email</label>
              <input type="email" class="form-control" v-model="form.email" required />
            </div>

            <div class="mb-3">
              <label class="form-label">Password</label>
              <input type="password" class="form-control" v-model="form.password" required minlength="6" />
            </div>

            <button type="submit" class="btn btn-primary w-100" :disabled="loading">
              {{ loading ? 'Registering...' : 'Register' }}
            </button>
          </form>

          <div class="text-center mt-3">
            <router-link to="/login">Already have an account? Login</router-link>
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
      role: 'student',
      form: {
        name: '',
        email: '',
        password: '',
        roll_number: '',
        course: '',
        cgpa: null,
        phone: '',
        company_name: '',
        hr_contact: '',
        website: ''
      },
      error: '',
      success: '',
      loading: false
    }
  },
  methods: {
    async register() {
      this.error = ''
      this.success = ''
      this.loading = true
      
      try {
        const endpoint = this.role === 'student' ? '/api/register/student' : '/api/register/company'
        const response = await api.post(endpoint, this.form)
        
        this.success = response.data.message
        setTimeout(() => {
          this.$router.push('/login')
        }, 2000)
      } catch (err) {
        this.error = err.response?.data?.error || 'Registration failed'
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style>
</style>