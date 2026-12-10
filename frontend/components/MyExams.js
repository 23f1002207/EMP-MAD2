const MyExams = {
  components: { ExamDetail },
  data() {
    return { exams: [], viewing: null, search: '' }
  },
  computed: {
    filtered() {
      return this.exams.filter(e =>
        matches(this.search, e.course_code, e.course_name, e.name, e.type, e.exam_date))
    }
  },
  async mounted() {
    const res = await fetch('/api/examiner/exams')
    this.exams = await res.json()
  },
  template: `
    <div class="container">
      <h5 class="mb-3">Exams</h5>

      <ExamDetail v-if="viewing" :exam="viewing" @close="viewing = null" />

      <div class="row mb-3">
        <div class="col-md-6"><input v-model="search" class="form-control" placeholder="Search..." /></div>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr>
            <th>Course ID</th><th>Exam</th><th>Type</th><th>Duration (min)</th>
            <th>Max marks</th><th>Exam date</th><th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="e in filtered" :key="e.id">
            <td>{{ e.course_code }}</td>
            <td>{{ e.name }}</td>
            <td>{{ e.type }}</td>
            <td>{{ e.duration }}</td>
            <td>{{ e.marks }}</td>
            <td>{{ e.exam_date }}</td>
            <td><button class="btn btn-sm btn-secondary" @click="viewing = e">View</button></td>
          </tr>
        </tbody>
      </table>
      <p v-if="exams.length === 0" class="text-muted">No exams assigned to you yet.</p>
    </div>
  `
}
