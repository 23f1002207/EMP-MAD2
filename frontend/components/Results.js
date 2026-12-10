const Results = {
  props: ['admin'],
  data() {
    return { results: [], viewing: null, search: '' }
  },
  computed: {
    filtered() {
      return this.results.filter(r =>
        matches(this.search, r.username, r.student_name, r.examiner_name, r.course_name, r.exam_name))
    }
  },
  async mounted() {
    const res = await fetch(this.admin ? '/api/admin/evaluations' : '/api/student/results')
    this.results = await res.json()
  },
  template: `
    <div class="container">
      <h5 class="mb-3">{{ admin ? 'Evaluations' : 'Results' }}</h5>

      <div v-if="viewing" class="card card-body mb-3">
        <div class="d-flex justify-content-between">
          <h6>{{ viewing.course_name }} - {{ viewing.exam_name }}</h6>
          <button class="btn btn-sm btn-secondary" @click="viewing = null">Close</button>
        </div>
        <table class="table table-bordered table-sm mt-2">
          <thead>
            <tr><th>Rubric</th><th>Max marks</th><th>Marks obtained</th></tr>
          </thead>
          <tbody>
            <tr v-for="r in viewing.rubrics" :key="r.name">
              <td>{{ r.name }}</td>
              <td>{{ r.max_marks }}</td>
              <td>{{ r.marks_obtained }}</td>
            </tr>
          </tbody>
        </table>
        <p class="mb-0"><b>Remarks:</b> {{ viewing.remarks || 'No remarks' }}</p>
      </div>

      <div class="row mb-3">
        <div class="col-md-6"><input v-model="search" class="form-control" placeholder="Search..." /></div>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr>
            <th v-if="admin">Student</th><th v-if="admin">Examiner</th>
            <th>Course</th><th>Exam</th><th>Total marks</th><th>Marks obtained</th><th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in filtered" :key="r.id">
            <td v-if="admin">{{ r.username }} ({{ r.student_name }})</td>
            <td v-if="admin">{{ r.examiner_name }}</td>
            <td>{{ r.course_name }}</td>
            <td>{{ r.exam_name }}</td>
            <td>{{ r.total_marks }}</td>
            <td>{{ r.marks_secured }}</td>
            <td><button class="btn btn-sm btn-secondary" @click="viewing = r">View</button></td>
          </tr>
        </tbody>
      </table>
      <p v-if="results.length === 0" class="text-muted">No results yet.</p>
    </div>
  `
}
