<template>
  <div>
    <nav class="navbar navbar-dark bg-success">
      <div class="container-fluid">
        <span class="navbar-brand">Student Dashboard - {{ profile.name }}</span>
        <button class="btn btn-outline-light" @click="logout">Logout</button>
      </div>
    </nav>

    <div class="container mt-4">
      <ul class="nav nav-tabs mb-3">
        <li class="nav-item">
          <a class="nav-link" :class="{active: tab === 'drives'}" @click="tab = 'drives'" href="#">Available Drives</a>
        </li>
        <li class="nav-item">
          <a class="nav-link" :class="{active: tab === 'applications'}" @click="tab = 'applications'" href="#">My Applications</a>
        </li>
        <li class="nav-item">
          <a class="nav-link" :class="{active: tab === 'profile'}" @click="tab = 'profile'" href="#">Profile</a>
        </li>
      </ul>

      <div v-if="tab === 'drives'">
        <input type="text" class="form-control mb-3" placeholder="Search drives..." v-model="searchDrive" @input="loadDrives" />
        <div class="row">
          <div class="col-md-6 mb-3" v-for="drive in drives" :key="drive.id">
            <div class="card">
              <div class="card-body">
                <h5 class="card-title">{{ drive.job_title }}</h5>
                <h6 class="card-subtitle mb-2 text-muted">{{ drive.company_name }}</h6>
                <p class="card-text">{{ drive.job_description }}</p>
                <p><strong>Eligibility:</strong> {{ drive.eligibility_criteria }}</p>
                <p><strong>Deadline:</strong> {{ drive.application_deadline }}</p>
                <template v-if="!drive.has_applied">
                  <button
                    class="btn btn-primary"
                    :disabled="!isEligible(drive).eligible"
                    :title="isEligible(drive).reason"
                    @click="applyToDrive(drive.id)"
                  >Apply Now</button>
                  <div v-if="!isEligible(drive).eligible" class="text-danger small mt-1">
                    {{ isEligible(drive).reason }}
                  </div>
                </template>
                <span v-else class="badge bg-success">Already Applied</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div v-if="tab === 'applications'">
        <div class="d-flex justify-content-between mb-3">
          <h5>My Applications ({{ stats.total_applications }})</h5>
          <button class="btn btn-sm btn-primary" @click="exportApplications">Export as CSV</button>
        </div>
        <table class="table table-striped">
          <thead>
            <tr>
              <th>Company</th>
              <th>Job Title</th>
              <th>Applied Date</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="app in stats.applications" :key="app.id">
              <td>{{ app.company_name }}</td>
              <td>{{ app.job_title }}</td>
              <td>{{ formatDate(app.application_date) }}</td>
              <td><span class="badge" :class="getStatusClass(app.status)">{{ app.status }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="tab === 'profile'">
        <div class="card">
          <div class="card-body">
            <h5 class="card-title">Edit Profile</h5>
            <form @submit.prevent="updateProfile">
              <div class="mb-3">
                <label class="form-label">Name</label>
                <input type="text" class="form-control" v-model="profile.name" required />
              </div>
              <div class="mb-3">
                <label class="form-label">Email</label>
                <input type="email" class="form-control" v-model="profile.email" disabled />
              </div>
              <div class="mb-3">
                <label class="form-label">Roll Number</label>
                <input type="text" class="form-control" v-model="profile.roll_number" />
              </div>
              <div class="mb-3">
                <label class="form-label">Course</label>
                <input type="text" class="form-control" v-model="profile.course" />
              </div>
              <div class="mb-3">
                <label class="form-label">CGPA</label>
                <input type="number" step="0.01" class="form-control" v-model="profile.cgpa" />
              </div>
              <div class="mb-3">
                <label class="form-label">Phone</label>
                <input type="text" class="form-control" v-model="profile.phone" />
              </div>
              <button type="submit" class="btn btn-primary">Update Profile</button>
            </form>
            <hr />
            <h6 class="mt-3">Resume</h6>
            <div v-if="profile.resume_filename" class="mb-2">
              <span class="text-muted me-2">Current: {{ profile.resume_filename }}</span>
              <a :href="`http://localhost:5000/api/student/resume/${profile.resume_filename}`" target="_blank" class="btn btn-sm btn-outline-secondary">View Resume</a>
            </div>
            <div v-else class="mb-2 text-muted">No resume uploaded yet.</div>
            <div class="d-flex align-items-center gap-2">
              <input type="file" class="form-control form-control-sm" accept=".pdf,.doc,.docx" ref="resumeInput" @change="onResumeSelected" style="max-width:300px" />
              <button class="btn btn-sm btn-success" @click="uploadResume" :disabled="!selectedResume">Upload Resume</button>
            </div>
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
      tab: 'drives',
      profile: {},
      stats: { applications: [] },
      drives: [],
      searchDrive: '',
      selectedResume: null
    }
  },
  mounted() {
    this.loadProfile()
    this.loadDashboard()
    this.loadDrives()
  },
  methods: {
    async loadProfile() {
      try {
        const response = await api.get('/api/student/profile')
        this.profile = response.data
      } catch (err) {
        console.error(err)
      }
    },
    async loadDashboard() {
      try {
        const response = await api.get('/api/student/dashboard')
        this.stats = response.data
      } catch (err) {
        console.error(err)
      }
    },
    async loadDrives() {
      try {
        const response = await api.get('/api/student/drives', { params: { search: this.searchDrive } })
        this.drives = response.data
      } catch (err) {
        console.error('Error loading drives:', err)
        if (err.code === 'ECONNABORTED') {
          alert('Request timeout. Please try again.')
        }
      }
    },
    async applyToDrive(driveId) {
      try {
        await api.post(`/api/student/apply/${driveId}`)
        alert('Application submitted successfully!')
        this.loadDrives()
        this.loadDashboard()
      } catch (err) {
        alert(err.response?.data?.error || 'Failed to apply')
      }
    },
    async updateProfile() {
      try {
        await api.put('/api/student/profile', this.profile)
        alert('Profile updated successfully!')
      } catch (err) {
        alert('Failed to update profile')
      }
    },
    isEligible(drive) {
      const criteria = (drive.eligibility_criteria || '').toLowerCase()
      if (!criteria) return { eligible: true, reason: '' }

      // CGPA check
      const cgpaMatch = criteria.match(/(?:min(?:imum)?\s+)?cgpa\s*[>:=]+\s*(\d+(?:\.\d+)?)/)
      if (cgpaMatch) {
        const required = parseFloat(cgpaMatch[1])
        const studentCgpa = parseFloat(this.profile.cgpa) || 0
        if (studentCgpa < required) {
          return { eligible: false, reason: `Minimum CGPA required: ${required} (yours: ${studentCgpa})` }
        }
      }

      const courseMatch = criteria.match(/(?:course|branch|eligible\s+(?:for|branches?|courses?))\s*[:-]\s*([^\n.]+)/)
      if (courseMatch) {
        const allowed = courseMatch[1].split(/[,/|]/).map(s => s.trim()).filter(Boolean)
        const studentCourse = (this.profile.course || '').toLowerCase()
        if (allowed.length && !allowed.some(a => studentCourse.includes(a) || a.includes(studentCourse))) {
          return { eligible: false, reason: `Your course (${this.profile.course}) is not eligible. Allowed: ${allowed.join(', ')}` }
        }
      }

      return { eligible: true, reason: '' }
    },
    onResumeSelected(event) {
      this.selectedResume = event.target.files[0] || null
    },
    async uploadResume() {
      if (!this.selectedResume) return
      const formData = new FormData()
      formData.append('resume', this.selectedResume)
      try {
        const response = await api.post('/api/student/profile/resume', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
        alert('Resume uploaded successfully!')
        this.profile.resume_filename = response.data.resume_filename
        this.selectedResume = null
        this.$refs.resumeInput.value = ''
      } catch (err) {
        alert(err.response?.data?.error || 'Failed to upload resume')
      }
    },
    async downloadFile(filename) {
      try {
        const response = await api.get(`/api/student/download/${filename}`, { responseType: 'blob' })
        const url = window.URL.createObjectURL(new Blob([response.data]))
        const link = document.createElement('a')
        link.href = url
        link.setAttribute('download', filename)
        document.body.appendChild(link)
        link.click()
        link.remove()
        window.URL.revokeObjectURL(url)
      } catch (err) {
        alert('Failed to download file')
      }
    },
    async exportApplications() {
      try {
        const response = await api.post('/api/student/export-applications')

        if (response.data.status === 'completed') {
          await this.downloadFile(response.data.file)
          return
        }

        const taskId = response.data.task_id
        alert('Export started. Please wait while we generate your file...')

        const checkStatus = setInterval(async () => {
          try {
            const statusRes = await api.get(`/api/student/export-status/${taskId}`)
            if (statusRes.data.status === 'completed') {
              clearInterval(checkStatus)
              alert('Export completed! Downloading now...')
              await this.downloadFile(statusRes.data.file)
            }
          } catch (pollErr) {
            console.error('Error checking export status:', pollErr)
            clearInterval(checkStatus)
            alert('Error checking export status. The file may still be available in your downloads.')
          }
        }, 3000)

        setTimeout(() => {
          clearInterval(checkStatus)
        }, 120000)
        
      } catch (err) {
        console.error('Export error:', err)
        if (err.code === 'ECONNABORTED' || err.message.includes('timeout')) {
          alert('Request is taking longer than expected. The export may still be processing. Please check back in a moment or try again.')
        } else {
          alert(err.response?.data?.error || 'Failed to start export. Please try again.')
        }
      }
    },
    getStatusClass(status) {
      const classes = {
        'applied': 'bg-info',
        'shortlisted': 'bg-warning',
        'selected': 'bg-success',
        'rejected': 'bg-danger'
      }
      return classes[status] || 'bg-secondary'
    },
    formatDate(dateStr) {
      return new Date(dateStr).toLocaleDateString()
    },
    logout() {
      localStorage.clear()
      this.$router.push('/login')
    }
  }
}
</script>

<style>
</style>
