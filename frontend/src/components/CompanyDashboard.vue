<template>
  <div>
    <nav class="navbar navbar-dark bg-primary">
      <div class="container-fluid">
        <span class="navbar-brand">Company Dashboard</span>
        <button class="btn btn-outline-light" @click="logout">Logout</button>
      </div>
    </nav>

    <div class="container mt-4">
      <div class="alert alert-info" v-if="profile.approval_status === 'pending'">
        Your company registration is pending admin approval.
      </div>
      <div class="alert alert-danger" v-if="profile.approval_status === 'rejected'">
        Your company registration has been rejected.
      </div>

      <div class="row mb-4">
        <div class="col-md-6">
          <div class="card">
            <div class="card-body">
              <h5>Company: {{ profile.company_name }}</h5>
              <p>Status: <span class="badge" :class="getStatusClass(profile.approval_status)">{{ profile.approval_status }}</span></p>
            </div>
          </div>
        </div>
        <div class="col-md-6">
          <div class="card">
            <div class="card-body">
              <h5>Total Drives</h5>
              <h2>{{ stats.total_drives }}</h2>
            </div>
          </div>
        </div>
      </div>

      <div class="card mb-4" v-if="profile.approval_status === 'approved'">
        <div class="card-header d-flex justify-content-between align-items-center">
          <h5 class="mb-0">Create New Drive</h5>
          <button class="btn btn-sm btn-primary" @click="showCreateForm = !showCreateForm">
            {{ showCreateForm ? 'Cancel' : 'New Drive' }}
          </button>
        </div>
        <div class="card-body" v-if="showCreateForm">
          <form @submit.prevent="createDrive">
            <div class="mb-3">
              <label class="form-label">Job Title</label>
              <input type="text" class="form-control" v-model="newDrive.job_title" required />
            </div>
            <div class="mb-3">
              <label class="form-label">Job Description</label>
              <textarea class="form-control" v-model="newDrive.job_description" rows="3"></textarea>
            </div>
            <div class="mb-3">
              <label class="form-label">Eligibility Criteria</label>
              <textarea class="form-control" v-model="newDrive.eligibility_criteria" rows="2"></textarea>
            </div>
            <div class="mb-3">
              <label class="form-label">Application Deadline</label>
              <input type="date" class="form-control" v-model="newDrive.application_deadline" />
            </div>
            <button type="submit" class="btn btn-primary">Create Drive</button>
          </form>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h5 class="mb-0">My Placement Drives</h5>
        </div>
        <div class="card-body">
          <table class="table">
            <thead>
              <tr>
                <th>Job Title</th>
                <th>Status</th>
                <th>Applications</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="drive in stats.drives" :key="drive.id">
                <td>{{ drive.job_title }}</td>
                <td><span class="badge" :class="getStatusClass(drive.status)">{{ drive.status }}</span></td>
                <td>{{ drive.applications_count }}</td>
                <td>
                  <button class="btn btn-sm btn-info" @click="viewApplications(drive.id)">View Applications</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="modal" :class="{show: showApplicationsModal}" :style="{display: showApplicationsModal ? 'block' : 'none'}" v-if="showApplicationsModal">
        <div class="modal-dialog modal-lg">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title">Applications</h5>
              <button type="button" class="btn-close" @click="showApplicationsModal = false"></button>
            </div>
            <div class="modal-body">
              <table class="table">
                <thead>
                  <tr>
                    <th>Student Name</th>
                    <th>Roll Number</th>
                    <th>CGPA</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="app in applications" :key="app.id">
                    <td>{{ app.student_name }}</td>
                    <td>{{ app.roll_number }}</td>
                    <td>{{ app.cgpa }}</td>
                    <td><span class="badge" :class="getAppStatusClass(app.status)">{{ app.status }}</span></td>
                    <td>
                      <button class="btn btn-sm btn-info" @click="viewStudentProfile(app)">View</button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
      <div class="modal-backdrop fade" :class="{show: showApplicationsModal}" v-if="showApplicationsModal"></div>

      <!-- Student Profile Card Modal -->
      <div class="modal" :class="{show: showStudentModal}" :style="{display: showStudentModal ? 'block' : 'none'}" v-if="showStudentModal">
        <div class="modal-dialog modal-md">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title">Student Profile</h5>
              <button type="button" class="btn-close" @click="showStudentModal = false"></button>
            </div>
            <div class="modal-body" v-if="selectedStudent">
              <div class="d-flex align-items-center mb-3">
                <div class="rounded-circle bg-secondary text-white d-flex align-items-center justify-content-center me-3" style="width:60px;height:60px;font-size:1.5rem">
                  {{ selectedStudent.student_name.charAt(0).toUpperCase() }}
                </div>
                <div>
                  <h5 class="mb-0">{{ selectedStudent.student_name }}</h5>
                  <small class="text-muted">{{ selectedStudent.course }}</small>
                </div>
              </div>
              <table class="table table-sm table-borderless">
                <tbody>
                  <tr><th>Email</th><td>{{ selectedStudent.student_email }}</td></tr>
                  <tr><th>Roll Number</th><td>{{ selectedStudent.roll_number }}</td></tr>
                  <tr><th>CGPA</th><td>{{ selectedStudent.cgpa }}</td></tr>
                  <tr><th>Phone</th><td>{{ selectedStudent.phone || '—' }}</td></tr>
                  <tr><th>Applied On</th><td>{{ formatDate(selectedStudent.application_date) }}</td></tr>
                  <tr>
                    <th>Resume</th>
                    <td>
                      <a v-if="selectedStudent.resume_filename" :href="`http://localhost:5000/api/student/resume/${selectedStudent.resume_filename}`" target="_blank" class="btn btn-sm btn-outline-primary">View Resume</a>
                      <span v-else class="text-muted">Not uploaded</span>
                    </td>
                  </tr>
                </tbody>
              </table>
              <hr />
              <h6>Update Application Status</h6>
              <div class="d-flex gap-2 align-items-center">
                <select class="form-select form-select-sm" v-model="newStatus" style="max-width:200px">
                  <option value="">Select status</option>
                  <option value="shortlisted">Shortlist</option>
                  <option value="selected">Select</option>
                  <option value="rejected">Reject</option>
                </select>
                <button class="btn btn-sm btn-primary" @click="applyStatusUpdate" :disabled="!newStatus">Update</button>
              </div>
              <div class="mt-2">
                Current status: <span class="badge" :class="getAppStatusClass(selectedStudent.status)">{{ selectedStudent.status }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div class="modal-backdrop fade" :class="{show: showStudentModal}" v-if="showStudentModal"></div>
    </div>
  </div>
</template>

<script>
import api from '../api'

export default {
  data() {
    return {
      profile: {},
      stats: { drives: [] },
      showCreateForm: false,
      newDrive: {
        job_title: '',
        job_description: '',
        eligibility_criteria: '',
        application_deadline: ''
      },
      showApplicationsModal: false,
      applications: [],
      selectedDriveId: null,
      showStudentModal: false,
      selectedStudent: null,
      newStatus: ''
    }
  },
  mounted() {
    this.loadProfile()
    this.loadDashboard()
  },
  methods: {
    async loadProfile() {
      try {
        const response = await api.get('/api/company/profile')
        this.profile = response.data
      } catch (err) {
        console.error(err)
      }
    },
    async loadDashboard() {
      try {
        const response = await api.get('/api/company/dashboard')
        this.stats = response.data
      } catch (err) {
        console.error(err)
      }
    },
    async createDrive() {
      try {
        await api.post('/api/company/drives', this.newDrive)
        alert('Drive created successfully! Awaiting admin approval.')
        this.showCreateForm = false
        this.newDrive = { job_title: '', job_description: '', eligibility_criteria: '', application_deadline: '' }
        this.loadDashboard()
      } catch (err) {
        alert(err.response?.data?.error || 'Failed to create drive')
      }
    },
    async viewApplications(driveId) {
      try {
        const response = await api.get(`/api/company/drive/${driveId}/applications`)
        this.applications = response.data
        this.selectedDriveId = driveId
        this.showApplicationsModal = true
      } catch (err) {
        alert('Failed to load applications')
      }
    },
    async updateStatus(appId, status) {
      if (!status) return
      try {
        await api.put(`/api/company/application/${appId}/status`, { status })
        alert('Status updated successfully')
        this.viewApplications(this.selectedDriveId)
      } catch (err) {
        alert('Failed to update status')
      }
    },
    viewStudentProfile(app) {
      this.selectedStudent = app
      this.newStatus = ''
      this.showStudentModal = true
    },
    async applyStatusUpdate() {
      if (!this.newStatus || !this.selectedStudent) return
      try {
        await api.put(`/api/company/application/${this.selectedStudent.id}/status`, { status: this.newStatus })
        this.selectedStudent.status = this.newStatus
        this.newStatus = ''

        const response = await api.get(`/api/company/drive/${this.selectedDriveId}/applications`)
        this.applications = response.data
        alert('Status updated successfully')
      } catch (err) {
        alert('Failed to update status')
      }
    },
    formatDate(dateStr) {
      return new Date(dateStr).toLocaleDateString()
    },
    getStatusClass(status) {
      const classes = {
        'pending': 'bg-warning',
        'approved': 'bg-success',
        'closed': 'bg-secondary'
      }
      return classes[status] || 'bg-secondary'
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
    logout() {
      localStorage.clear()
      this.$router.push('/login')
    }
  }
}
</script>

<style>
.modal.show {
  display: block;
  background: rgba(0,0,0,0.5);
}
</style>
