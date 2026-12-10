const App = {
  components: {
    Login, Register, Profile, ChangePassword, Students, Examiners, AddAdmin,
    Courses, Exams, MyExams, Slots, Bookings, Evaluations, StudentExams, Results, Analytics, Report
  },
  data() {
    return { page: 'login', user: null, notice: '' }
  },
  methods: {
    onLogin(user) {
      this.user = user
      this.notice = ''
      this.page = 'profile'
    },
    onAdminAdded(data) {
      this.user = null
      this.page = 'login'
      this.notice = 'New admin created. Username: ' + data.username + ', Password: ' + data.password
    },
    async logout() {
      await fetch('/api/logout', { method: 'POST' })
      this.user = null
      this.page = 'login'
    }
  },
  template: `
    <div>
      <nav v-if="user" class="navbar navbar-dark bg-dark px-3 mb-4">
        <span class="navbar-brand">EMP</span>
        <div>
          <button class="btn btn-sm btn-outline-light me-2" @click="page = 'profile'">Profile</button>

          <template v-if="user.role === 'Admin'">
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'students'">Students</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'examiners'">Examiners</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'courses'">Courses</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'exams'">Exams</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'slots'">Slots</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'bookings'">Bookings</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'evaluations'">Evaluations</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'analytics'">Analytics</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'addadmin'">Add Admin</button>
          </template>

          <template v-if="user.role === 'Examiner'">
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'myexams'">Exams</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'slots'">Slots</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'bookings'">Bookings</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'evaluations'">Evaluations</button>
          </template>

          <template v-if="user.role === 'Student'">
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'myexams'">Exams</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'bookings'">Bookings</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'results'">Results</button>
            <button class="btn btn-sm btn-outline-light me-2" @click="page = 'report'">Report</button>
          </template>

          <button class="btn btn-sm btn-outline-light me-2" @click="page = 'password'">Change Password</button>
          <button class="btn btn-sm btn-light" @click="logout">Logout ({{ user.username }})</button>
        </div>
      </nav>

      <div class="container">
        <h3 v-if="!user" class="text-center mt-5 mb-4">Examination Management Portal</h3>

        <div v-if="!user" style="max-width: 450px; margin: auto">
          <Login v-if="page === 'login'" :notice="notice" @loggedin="onLogin" @register="page = 'register'" />
          <Register v-if="page === 'register'" @registered="onLogin" @back="page = 'login'" />
        </div>

        <template v-if="user">
          <Profile v-if="page === 'profile'" />
          <ChangePassword v-if="page === 'password'" />
          <Students v-if="page === 'students'" />
          <Examiners v-if="page === 'examiners'" />
          <AddAdmin v-if="page === 'addadmin'" @added="onAdminAdded" />
          <Courses v-if="page === 'courses'" />
          <Exams v-if="page === 'exams'" />
          <Slots v-if="page === 'slots'" :role="user.role" />
          <Bookings v-if="page === 'bookings'"
                    :url="user.role === 'Admin' ? '/api/admin/bookings' : user.role === 'Examiner' ? '/api/examiner/bookings/all' : '/api/student/bookings'"
                    :own="user.role === 'Student'" />
          <MyExams v-if="page === 'myexams' && user.role === 'Examiner'" />
          <StudentExams v-if="page === 'myexams' && user.role === 'Student'" />
          <Evaluations v-if="page === 'evaluations' && user.role === 'Examiner'" />
          <Results v-if="page === 'evaluations' && user.role === 'Admin'" :admin="true" />
          <Results v-if="page === 'results'" />
          <Analytics v-if="page === 'analytics'" />
          <Report v-if="page === 'report'" />
        </template>
      </div>
    </div>
  `
}
