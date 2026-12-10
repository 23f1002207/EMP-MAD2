const Evaluations = {
  components: { Evaluate },
  data() {
    return { rows: [], evaluating: null, search: '' }
  },
  computed: {
    filtered() {
      return this.rows.filter(r =>
        matches(this.search, r.username, r.student_name, r.course_code, r.course_name, r.exam_name))
    }
  },
  mounted() {
    this.load()
  },
  methods: {
    async load() {
      const res = await fetch('/api/examiner/bookings')
      this.rows = await res.json()
    },
    back() {
      this.evaluating = null
      this.load()
    }
  },
  template: `
    <div class="container">
      <Evaluate v-if="evaluating" :booking-id="evaluating" @back="back" />

      <div v-else>
        <h5 class="mb-3">Evaluations</h5>

        <div class="row mb-3">
          <div class="col-md-6"><input v-model="search" class="form-control" placeholder="Search..." /></div>
        </div>

        <table class="table table-bordered">
          <thead>
            <tr><th>Student username</th><th>Course</th><th>Exam</th><th></th></tr>
          </thead>
          <tbody>
            <tr v-for="r in filtered" :key="r.booking_id">
              <td>{{ r.username }}</td>
              <td>{{ r.course_name }}</td>
              <td>{{ r.exam_name }}</td>
              <td>
                <button class="btn btn-sm btn-primary" @click="evaluating = r.booking_id">
                  {{ r.evaluated ? 'Edit marks' : 'Evaluate' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="rows.length === 0" class="text-muted">No students have booked your slots yet.</p>
      </div>
    </div>
  `
}
