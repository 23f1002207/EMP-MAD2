const StudentExams = {
  data() {
    return {
      exams: [], viewing: null, slotsExam: null, slots: [],
      search: '', subject: '', error: '', message: ''
    }
  },
  computed: {
    subjects() {
      return [...new Set(this.exams.map(e => e.course_name))].sort()
    },
    filtered() {
      return this.exams.filter(e =>
        (!this.subject || e.course_name === this.subject) &&
        matches(this.search, e.name, e.course_name, e.course_code, e.type, e.examiner_name))
    },
    hasBooking() {
      return this.slots.some(s => s.booking_id)
    }
  },
  mounted() {
    this.load()
  },
  methods: {
    async load() {
      const res = await fetch('/api/student/exams')
      this.exams = await res.json()
    },
    view(exam) {
      this.viewing = exam
      this.slotsExam = null
    },
    openSlots(exam) {
      this.viewing = null
      this.slotsExam = exam
      this.error = ''
      this.message = ''
      this.loadSlots()
    },
    async loadSlots() {
      const res = await fetch('/api/student/exams/' + this.slotsExam.id + '/slots')
      this.slots = await res.json()
    },
    async book(slot) {
      this.error = ''
      this.message = ''
      const res = await fetch('/api/student/slots/' + slot.id + '/book', { method: 'POST' })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
      } else {
        this.error = data.error
      }
      this.loadSlots()
    },
    async cancel(slot) {
      this.error = ''
      this.message = ''
      const res = await fetch('/api/student/bookings/' + slot.booking_id + '/cancel', { method: 'POST' })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
      } else {
        this.error = data.error
      }
      this.loadSlots()
    }
  },
  template: `
    <div class="container">
      <h5 class="mb-3">Exams</h5>

      <div v-if="viewing" class="card card-body mb-3">
        <div class="d-flex justify-content-between">
          <h6>{{ viewing.name }} - Rubrics</h6>
          <button class="btn btn-sm btn-secondary" @click="viewing = null">Close</button>
        </div>
        <table class="table table-bordered table-sm mt-2 mb-0">
          <thead>
            <tr><th>Name</th><th>Marks</th><th>Weightage (%)</th><th>Description</th></tr>
          </thead>
          <tbody>
            <tr v-for="r in viewing.rubrics" :key="r.id">
              <td>{{ r.name }}</td>
              <td>{{ r.max_marks }}</td>
              <td>{{ r.weightage }}</td>
              <td>{{ r.description }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="slotsExam" class="card card-body mb-3">
        <div class="d-flex justify-content-between">
          <h6>{{ slotsExam.name }} - Slots on {{ slotsExam.exam_date }}</h6>
          <button class="btn btn-sm btn-secondary" @click="slotsExam = null">Close</button>
        </div>
        <div v-if="error" class="alert alert-danger mt-2">{{ error }}</div>
        <div v-if="message" class="alert alert-success mt-2">{{ message }}</div>
        <table class="table table-bordered table-sm mt-2 mb-0">
          <thead>
            <tr><th>Time</th><th>Seats left</th><th></th></tr>
          </thead>
          <tbody>
            <tr v-for="s in slots" :key="s.id">
              <td>{{ s.start_time }} - {{ s.end_time }}</td>
              <td>{{ s.available_seats }}</td>
              <td>
                <template v-if="s.booking_id">
                  <span class="me-2">Booked</span>
                  <span v-if="s.evaluated">(Evaluated)</span>
                  <button v-else-if="s.is_open" class="btn btn-sm btn-danger" @click="cancel(s)">Cancel</button>
                  <span v-else class="text-muted">(Closed)</span>
                </template>
                <span v-else-if="!s.is_open" class="text-muted">Closed</span>
                <template v-else-if="!hasBooking">
                  <button v-if="s.available_seats > 0" class="btn btn-sm btn-primary" @click="book(s)">Book</button>
                  <span v-else>Full</span>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="slots.length === 0" class="text-muted mt-2 mb-0">No slots have been created for this exam yet.</p>
      </div>

      <div class="row mb-3">
        <div class="col-md-6"><input v-model="search" class="form-control" placeholder="Search by exam name..." /></div>
        <div class="col-md-3">
          <select v-model="subject" class="form-select">
            <option value="">All subjects</option>
            <option v-for="s in subjects" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr>
            <th>Course ID</th><th>Subject</th><th>Exam</th><th>Type</th><th>Duration (min)</th>
            <th>Max marks</th><th>Examiner</th><th>Exam date</th><th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="e in filtered" :key="e.id">
            <td>{{ e.course_code }}</td>
            <td>{{ e.course_name }}</td>
            <td>{{ e.name }}</td>
            <td>{{ e.type }}</td>
            <td>{{ e.duration }}</td>
            <td>{{ e.marks }}</td>
            <td>{{ e.examiner_name }}</td>
            <td>{{ e.exam_date }}</td>
            <td>
              <button class="btn btn-sm btn-secondary me-2" @click="view(e)">View</button>
              <button class="btn btn-sm btn-primary" @click="openSlots(e)">Slot</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="exams.length === 0" class="text-muted">No exams for your class yet.</p>
    </div>
  `
}
