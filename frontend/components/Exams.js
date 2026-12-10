const Exams = {
  components: { ExamDetail },
  data() {
    return {
      exams: [], courses: [], examiners: [], search: '', courseFilter: '',
      form: null, viewing: null, error: '', message: ''
    }
  },
  computed: {
    courseCodes() {
      return [...new Set(this.exams.map(e => e.course_code))].sort()
    },
    filtered() {
      return this.exams.filter(e =>
        (!this.courseFilter || e.course_code === this.courseFilter) &&
        matches(this.search, e.course_code, e.course_name, e.class_name, e.name, e.type, e.examiner_name))
    }
  },
  mounted() {
    this.load()
  },
  methods: {
    async load() {
      let res = await fetch('/api/admin/exams')
      this.exams = await res.json()
      res = await fetch('/api/admin/courses')
      this.courses = await res.json()
    },
    async loadExaminers(code) {
      const res = await fetch('/api/admin/courses/' + code + '/examiners')
      this.examiners = await res.json()
    },
    openAdd() {
      this.form = {
        course_code: '', name: '', type: 'Viva', duration: '', marks: '', examiner_id: '',
        slot_creation_date: '', booking_start_date: '', booking_end_date: '', exam_date: '',
        instructions: '',
        rubrics: [{ name: '', max_marks: '', description: '' }]
      }
      this.examiners = []
      this.viewing = null
      this.error = ''
      this.message = ''
    },
    openEdit(exam) {
      this.form = JSON.parse(JSON.stringify(exam))
      this.loadExaminers(exam.course_code)
      this.viewing = null
      this.error = ''
      this.message = ''
    },
    onCourse(code) {
      this.form.examiner_id = ''
      this.examiners = []
      if (code) this.loadExaminers(code)
    },
    addRubric() {
      this.form.rubrics.push({ name: '', max_marks: '', description: '' })
    },
    removeRubric(i) {
      this.form.rubrics.splice(i, 1)
    },
    percent(r) {
      const marks = Number(this.form.marks)
      if (!marks || !r.max_marks) return '0 %'
      return (Number(r.max_marks) / marks * 100).toFixed(2) + ' %'
    },
    totalRubricMarks() {
      return this.form.rubrics.reduce((sum, r) => sum + (Number(r.max_marks) || 0), 0)
    },
    async save() {
      const isEdit = !!this.form.id
      const res = await fetch(isEdit ? '/api/admin/exams/' + this.form.id : '/api/admin/exams', {
        method: isEdit ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(this.form)
      })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
        this.error = ''
        this.form = null
        this.load()
      } else {
        this.error = data.error
      }
    },
    async remove(exam) {
      if (!confirm('Delete exam ' + exam.name + '?')) return
      await fetch('/api/admin/exams/' + exam.id, { method: 'DELETE' })
      this.message = 'Exam deleted'
      this.load()
    }
  },
  template: `
    <div class="container">
      <div class="d-flex justify-content-between mb-3">
        <h5>Exams</h5>
        <button class="btn btn-success" @click="openAdd">Add Exam</button>
      </div>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <ExamDetail v-if="viewing" :exam="viewing" @close="viewing = null" />

      <div v-if="form" class="card card-body mb-3">
        <h6>{{ form.id ? 'Edit exam' : 'New exam' }}</h6>
        <div class="row">
          <div class="col-md-3 mb-2">
            <label>Course</label>
            <select v-model="form.course_code" class="form-select" :disabled="!!form.id"
                    @change="onCourse($event.target.value)">
              <option value="">Select course</option>
              <option v-for="c in courses" :key="c.code" :value="c.code">{{ c.code }} - {{ c.name }} (Class {{ c.class_name }})</option>
            </select>
          </div>
          <div class="col-md-3 mb-2">
            <label>Exam name</label>
            <input v-model="form.name" class="form-control" />
          </div>
          <div class="col-md-2 mb-2">
            <label>Type</label>
            <select v-model="form.type" class="form-select">
              <option>Viva</option>
              <option>Practical</option>
              <option>Project Demo</option>
              <option>Assessment</option>
            </select>
          </div>
          <div class="col-md-2 mb-2">
            <label>Duration (min)</label>
            <input v-model="form.duration" type="number" class="form-control" />
          </div>
          <div class="col-md-2 mb-2">
            <label>Max marks</label>
            <input v-model="form.marks" type="number" class="form-control" />
          </div>
        </div>

        <div class="row">
          <div class="col-md-4 mb-2">
            <label>Examiner (same department as the course)</label>
            <select v-model="form.examiner_id" class="form-select">
              <option value="">Select examiner</option>
              <option v-for="e in examiners" :key="e.id" :value="e.id">{{ e.name }} ({{ e.username }}, {{ e.department }})</option>
            </select>
          </div>
          <div class="col-md-2 mb-2">
            <label>Slot creation date</label>
            <input v-model="form.slot_creation_date" type="date" class="form-control" />
          </div>
          <div class="col-md-2 mb-2">
            <label>Booking from</label>
            <input v-model="form.booking_start_date" type="date" class="form-control" />
          </div>
          <div class="col-md-2 mb-2">
            <label>Booking to</label>
            <input v-model="form.booking_end_date" type="date" class="form-control" />
          </div>
          <div class="col-md-2 mb-2">
            <label>Exam date</label>
            <input v-model="form.exam_date" type="date" class="form-control" />
          </div>
        </div>

        <div class="mb-2">
          <label>Instructions (sent to students in the reminder mail)</label>
          <textarea v-model="form.instructions" class="form-control" rows="2"></textarea>
        </div>

        <label class="mt-2">Rubrics</label>
        <div v-for="(r, i) in form.rubrics" :key="i" class="row mb-2">
          <div class="col-md-3"><input v-model="r.name" class="form-control" placeholder="Rubric name" /></div>
          <div class="col-md-2"><input v-model="r.max_marks" type="number" class="form-control" placeholder="Marks" /></div>
          <div class="col-md-2"><input :value="percent(r)" class="form-control" disabled /></div>
          <div class="col-md-4"><input v-model="r.description" class="form-control" placeholder="Description" /></div>
          <div class="col-md-1"><button class="btn btn-outline-danger w-100" @click="removeRubric(i)">X</button></div>
        </div>
        <div class="mb-3">
          <button class="btn btn-sm btn-outline-primary me-3" @click="addRubric">Add rubric</button>
          Total rubric marks: <b>{{ totalRubricMarks() }}</b> / {{ form.marks || 0 }} (must be equal, so the total is 100 %)
        </div>

        <div>
          <button class="btn btn-primary me-2" @click="save">Save</button>
          <button class="btn btn-secondary" @click="form = null">Cancel</button>
        </div>
      </div>

      <div class="row mb-3">
        <div class="col-md-6"><input v-model="search" class="form-control" placeholder="Search..." /></div>
        <div class="col-md-3">
          <select v-model="courseFilter" class="form-select">
            <option value="">All courses</option>
            <option v-for="c in courseCodes" :key="c" :value="c">{{ c }}</option>
          </select>
        </div>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr><th>Course ID</th><th>Class</th><th>Exam</th><th>Type</th><th>Examiner</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="e in filtered" :key="e.id">
            <td>{{ e.course_code }}</td>
            <td>{{ e.class_name }}</td>
            <td>{{ e.name }}</td>
            <td>{{ e.type }}</td>
            <td>{{ e.examiner_name }}</td>
            <td>
              <button class="btn btn-sm btn-secondary me-2" @click="viewing = e; form = null">View</button>
              <button class="btn btn-sm btn-primary me-2" @click="openEdit(e)">Edit</button>
              <button class="btn btn-sm btn-danger" @click="remove(e)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  `
}
