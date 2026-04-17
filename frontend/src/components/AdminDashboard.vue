<template>
  <div>
    <nav class="navbar navbar-dark bg-dark">
      <div class="container-fluid">
        <span class="navbar-brand">Admin Dashboard</span>
        <button class="btn btn-outline-light" @click="logout">Logout</button>
      </div>
    </nav>

    <div class="container mt-4">
      <div class="row mb-4">
        <div class="col-md-4">
          <div class="card text-center">
            <div class="card-body">
              <h5>Total Students</h5>
              <h2>{{ stats.total_students }}</h2>
            </div>
          </div>
        </div>
        <div class="col-md-4">
          <div class="card text-center">
            <div class="card-body">
              <h5>Total Companies</h5>
              <h2>{{ stats.total_companies }}</h2>
            </div>
          </div>
        </div>
        <div class="col-md-4">
          <div class="card text-center">
            <div class="card-body">
              <h5>Total Drives</h5>
              <h2>{{ stats.total_drives }}</h2>
            </div>
          </div>
        </div>
      </div>

      <ul class="nav nav-tabs mb-3">
        <li class="nav-item">
          <a class="nav-link" :class="{active: tab === 'companies'}" @click="tab = 'companies'" href="#">Companies</a>
        </li>
        <li class="nav-item">
          <a class="nav-link" :class="{active: tab === 'students'}" @click="tab = 'students'" href="#">Students</a>
        </li>
        <li class="nav-item">
          <a class="nav-link" :class="{active: tab === 'drives'}" @click="tab = 'drives'" href="#">Drives</a>
        </li>
      </ul>

      <div v-if="tab === 'companies'">
        <input type="text" class="form-control mb-3" placeholder="Search companies..." v-model="searchCompany" @input="loadCompanies" />
        <table class="table table-striped">
          <thead>
            <tr>
              <th>Company Name</th>
              <th>Email</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="company in companies" :key="company.id">
              <td>{{ company.company_name }}</td>
              <td>{{ company.email }}</td>
              <td><span class="badge" :class="getStatusClass(company.approval_status)">{{ company.approval_status }}</span></td>
              <td>
                <button v-if="company.approval_status === 'pending'" class="btn btn-sm btn-success me-1" @click="approveCompany(company.id)">Approve</button>
                <button v-if="company.approval_status === 'pending'" class="btn btn-sm btn-danger me-1" @click="rejectCompany(company.id)">Reject</button>
                <button v-if="company.approval_status !== 'blacklisted'" class="btn btn-sm btn-warning" @click="blacklistCompany(company.id)">Blacklist</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="tab === 'students'">
        <input type="text" class="form-control mb-3" placeholder="Search students..." v-model="searchStudent" @input="loadStudents" />
        <table class="table table-striped">
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Roll Number</th>
              <th>CGPA</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="student in students" :key="student.id">
              <td>{{ student.name }}</td>
              <td>{{ student.email }}</td>
              <td>{{ student.roll_number }}</td>
              <td>{{ student.cgpa }}</td>
              <td>
                <button class="btn btn-sm btn-info me-1" @click="viewStudentDetail(student.id)">View</button>
                <button v-if="!student.is_blacklisted" class="btn btn-sm btn-warning" @click="blacklistStudent(student.id)">Blacklist</button>
                <span v-else class="badge bg-danger">Blacklisted</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="tab === 'drives'">
        <table class="table table-striped">
          <thead>
            <tr>
              <th>Job Title</th>
              <th>Company</th>
              <th>Status</th>
              <th>Applications</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="drive in drives" :key="drive.id">
              <td>{{ drive.job_title }}</td>
              <td>{{ drive.company_name }}</td>
              <td><span class="badge" :class="getStatusClass(drive.status)">{{ drive.status }}</span></td>
              <td>{{ drive.applications_count }}</td>
              <td>
                <button class="btn btn-sm btn-info me-1" @click="viewDriveDetail(drive.id)">View Details</button>
                <button v-if="drive.status === 'pending'" class="btn btn-sm btn-success me-1" @click="approveDrive(drive.id)">Approve</button>
                <button v-if="drive.status === 'pending'" class="btn btn-sm btn-danger" @click="rejectDrive(drive.id)">Reject</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Student Detail Modal -->
    <div class="modal" :class="{show: showStudentModal}" :style="{display: showStudentModal ? 'block' : 'none'}" v-if="showStudentModal">
      <div class="modal-dialog modal-lg">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Student Details</h5>
            <button type="button" class="btn-close" @click="showStudentModal = false"></button>
          </div>
          <div class="modal-body" v-if="studentDetail">
            <div class="d-flex align-items-center mb-3">
              <div class="rounded-circle bg-secondary text-white d-flex align-items-center justify-content-center me-3" style="width:60px;height:60px;font-size:1.5rem">
                {{ studentDetail.name.charAt(0).toUpperCase() }}
              </div>
              <div>
                <h5 class="mb-0">{{ studentDetail.name }}</h5>
                <small class="text-muted">{{ studentDetail.course }}</small>
              </div>
            </div>
            <table class="table table-sm table-borderless">
              <tbody>
                <tr><th>Email</th><td>{{ studentDetail.email }}</td></tr>
                <tr><th>Roll Number</th><td>{{ studentDetail.roll_number }}</td></tr>
                <tr><th>CGPA</th><td>{{ studentDetail.cgpa }}</td></tr>
                <tr><th>Phone</th><td>{{ studentDetail.phone || '—' }}</td></tr>
                <tr><th>Status</th><td><span :class="studentDetail.is_blacklisted ? 'badge bg-danger' : 'badge bg-success'">{{ studentDetail.is_blacklisted ? 'Blacklisted' : 'Active' }}</span></td></tr>
                <tr>
                  <th>Resume</th>
                  <td>
                    <a v-if="studentDetail.resume_filename" :href="`http://localhost:5000/api/student/resume/${studentDetail.resume_filename}`" target="_blank" class="btn btn-sm btn-outline-primary">View Resume</a>
                    <span v-else class="text-muted">Not uploaded</span>
                  </td>
                </tr>
              </tbody>
            </table>
            <h6 class="mt-3">Application History</h6>
            <table class="table table-sm table-striped" v-if="studentDetail.applications && studentDetail.applications.length">
              <thead><tr><th>Company</th><th>Job Title</th><th>Status</th><th>Date</th></tr></thead>
              <tbody>
                <tr v-for="app in studentDetail.applications" :key="app.id">
                  <td>{{ app.company_name }}</td>
                  <td>{{ app.job_title }}</td>
                  <td><span class="badge" :class="getAppStatusClass(app.status)">{{ app.status }}</span></td>
                  <td>{{ formatDate(app.application_date) }}</td>
                </tr>
              </tbody>
            </table>
            <p v-else class="text-muted">No applications yet.</p>
          </div>
        </div>
      </div>
    </div>
    <div class="modal-backdrop fade" :class="{show: showStudentModal}" v-if="showStudentModal"></div>

    <!-- Drive Detail Modal -->
    <div class="modal" :class="{show: showDriveModal}" :style="{display: showDriveModal ? 'block' : 'none'}" v-if="showDriveModal">
      <div class="modal-dialog modal-md">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Drive Details</h5>
            <button type="button" class="btn-close" @click="showDriveModal = false"></button>
          </div>
          <div class="modal-body" v-if="driveDetail">
            <table class="table table-sm table-borderless">
              <tbody>
                <tr><th>Job Title</th><td>{{ driveDetail.job_title }}</td></tr>
                <tr><th>Company</th><td>{{ driveDetail.company_name }}</td></tr>
                <tr><th>Website</th><td><a :href="driveDetail.company_website" target="_blank">{{ driveDetail.company_website || '—' }}</a></td></tr>
                <tr><th>Status</th><td><span class="badge" :class="getStatusClass(driveDetail.status)">{{ driveDetail.status }}</span></td></tr>
                <tr><th>Deadline</th><td>{{ driveDetail.application_deadline || '—' }}</td></tr>
                <tr><th>Applications</th><td>{{ driveDetail.applications_count }}</td></tr>
                <tr><th>Created</th><td>{{ formatDate(driveDetail.created_at) }}</td></tr>
              </tbody>
            </table>
            <div class="mb-3">
              <strong>Job Description</strong>
              <p class="mt-1">{{ driveDetail.job_description || '—' }}</p>
            </div>
            <div>
              <strong>Eligibility Criteria</strong>
              <p class="mt-1">{{ driveDetail.eligibility_criteria || '—' }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
    <div class="modal-backdrop fade" :class="{show: showDriveModal}" v-if="showDriveModal"></div>
  </div>
</template>

<script>
import api from '../api'

export default {
  data() {
    return {
      stats: {},
      tab: 'companies',
      companies: [],
      students: [],
      drives: [],
      searchCompany: '',
      searchStudent: '',
      showStudentModal: false,
      studentDetail: null,
      showDriveModal: false,
      driveDetail: null
    }
  },
  mounted() {
    this.loadDashboard()
    this.loadCompanies()
    this.loadStudents()
    this.loadDrives()
  },
  methods: {
    async loadDashboard() {
      try {
        const response = await api.get('/api/admin/dashboard')
        this.stats = response.data
      } catch (err) {
        console.error(err)
      }
    },
    async loadCompanies() {
      try {
        const response = await api.get('/api/admin/companies', { params: { search: this.searchCompany } })
        this.companies = response.data
      } catch (err) {
        console.error(err)
      }
    },
    async loadStudents() {
      try {
        const response = await api.get('/api/admin/students', { params: { search: this.searchStudent } })
        this.students = response.data
      } catch (err) {
        console.error(err)
      }
    },
    async loadDrives() {
      try {
        const response = await api.get('/api/admin/drives')
        this.drives = response.data
      } catch (err) {
        console.error(err)
      }
    },
    async approveCompany(id) {
      try {
        await api.post(`/api/admin/company/${id}/approve`)
        this.loadCompanies()
        this.loadDashboard()
      } catch (err) {
        alert('Failed to approve company')
      }
    },
    async rejectCompany(id) {
      try {
        await api.post(`/api/admin/company/${id}/reject`)
        this.loadCompanies()
        this.loadDashboard()
      } catch (err) {
        alert('Failed to reject company')
      }
    },
    async blacklistCompany(id) {
      if (confirm('Are you sure you want to blacklist this company?')) {
        try {
          await api.post(`/api/admin/company/${id}/blacklist`)
          this.loadCompanies()
          this.loadDashboard()
        } catch (err) {
          alert('Failed to blacklist company')
        }
      }
    },
    async blacklistStudent(id) {
      if (confirm('Are you sure you want to blacklist this student?')) {
        try {
          await api.post(`/api/admin/student/${id}/blacklist`)
          this.loadStudents()
          this.loadDashboard()
        } catch (err) {
          alert('Failed to blacklist student')
        }
      }
    },
    async approveDrive(id) {
      try {
        await api.post(`/api/admin/drive/${id}/approve`)
        this.loadDrives()
        this.loadDashboard()
      } catch (err) {
        alert('Failed to approve drive')
      }
    },
    async rejectDrive(id) {
      try {
        await api.post(`/api/admin/drive/${id}/reject`)
        this.loadDrives()
      } catch (err) {
        alert('Failed to reject drive')
      }
    },
    async viewStudentDetail(id) {
      try {
        const response = await api.get(`/api/admin/student/${id}`)
        this.studentDetail = response.data
        this.showStudentModal = true
      } catch (err) {
        alert('Failed to load student details')
      }
    },
    async viewDriveDetail(id) {
      try {
        const response = await api.get(`/api/admin/drive/${id}/detail`)
        this.driveDetail = response.data
        this.showDriveModal = true
      } catch (err) {
        alert('Failed to load drive details')
      }
    },
    getAppStatusClass(status) {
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
    getStatusClass(status) {
      const classes = {
        'pending': 'bg-warning',
        'approved': 'bg-success',
        'rejected': 'bg-danger',
        'blacklisted': 'bg-dark',
        'closed': 'bg-secondary'
      }
      return classes[status] || 'bg-secondary'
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