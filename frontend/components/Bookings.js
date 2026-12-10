const Bookings = {
  props: ['url', 'own'],
  data() {
    return { rows: [], search: '' }
  },
  computed: {
    filtered() {
      return this.rows.filter(r =>
        matches(this.search, r.username, r.student_name, r.course_code, r.course_name,
                r.exam_name, r.date, r.booked_on, r.status))
    }
  },
  async mounted() {
    const res = await fetch(this.url)
    this.rows = await res.json()
  },
  template: `
    <div class="container">
      <h5 class="mb-3">Bookings</h5>

      <div class="row mb-3">
        <div class="col-md-6"><input v-model="search" class="form-control" placeholder="Search..." /></div>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr>
            <th v-if="!own">Student username</th><th v-if="!own">Student</th><th>Course</th><th>Exam</th>
            <th>Date</th><th>Time</th><th>Booked on</th><th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in filtered" :key="r.booking_id">
            <td v-if="!own">{{ r.username }}</td>
            <td v-if="!own">{{ r.student_name }}</td>
            <td>{{ r.course_name }}</td>
            <td>{{ r.exam_name }}</td>
            <td>{{ r.date }}</td>
            <td>{{ r.start_time }} - {{ r.end_time }}</td>
            <td>{{ r.booked_on }}</td>
            <td>{{ r.status }}</td>
          </tr>
        </tbody>
      </table>
      <p v-if="rows.length === 0" class="text-muted">No bookings yet.</p>
    </div>
  `
}
