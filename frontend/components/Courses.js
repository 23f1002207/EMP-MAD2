const Courses = {
  data() {
    return {
      courses: [], editing: null, showAdd: false, search: '',
      code: '', name: '', class_name: '', description: '',
      error: '', message: ''
    }
  },
  computed: {
    filtered() {
      return this.courses.filter(c => matches(this.search, c.code, c.name, c.class_name))
    }
  },
  mounted() {
    this.load()
  },
  methods: {
    async load() {
      const res = await fetch('/api/admin/courses')
      this.courses = await res.json()
    },
    async add() {
      this.error = ''
      this.message = ''
      const res = await fetch('/api/admin/courses', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          code: this.code, name: this.name,
          class_name: this.class_name, description: this.description
        })
      })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
        this.code = ''
        this.name = ''
        this.class_name = ''
        this.description = ''
        this.showAdd = false
        this.load()
      } else {
        this.error = data.error
      }
    },
    edit(course) {
      this.editing = { ...course }
      this.showAdd = false
      this.error = ''
      this.message = ''
    },
    async save() {
      const res = await fetch('/api/admin/courses/' + this.editing.code, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(this.editing)
      })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
        this.error = ''
        this.editing = null
        this.load()
      } else {
        this.error = data.error
      }
    },
    async remove(course) {
      if (!confirm('Delete course ' + course.code + '?')) return
      this.error = ''
      this.message = ''
      const res = await fetch('/api/admin/courses/' + course.code, { method: 'DELETE' })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
        this.load()
      } else {
        this.error = data.error
      }
    }
  },
  template: `
    <div class="container">
      <div class="d-flex justify-content-between mb-3">
        <h5>Courses</h5>
        <button class="btn btn-success" @click="showAdd = !showAdd; editing = null">Add Course</button>
      </div>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <div v-if="showAdd" class="card card-body mb-3">
        <h6>New course (course ID is stored in capital letters, e.g. ENG8, CHE8)</h6>
        <div class="row">
          <div class="col-md-3 mb-2"><input v-model="code" class="form-control" placeholder="Course ID" /></div>
          <div class="col-md-3 mb-2"><input v-model="name" class="form-control" placeholder="Course name" /></div>
          <div class="col-md-2 mb-2"><input v-model="class_name" class="form-control" placeholder="Class" /></div>
          <div class="col-md-4 mb-2"><input v-model="description" class="form-control" placeholder="Description" /></div>
        </div>
        <div>
          <button class="btn btn-primary me-2" @click="add">Add</button>
          <button class="btn btn-secondary" @click="showAdd = false">Cancel</button>
        </div>
      </div>

      <div v-if="editing" class="card card-body mb-3">
        <h6>Update {{ editing.code }}</h6>
        <div class="row">
          <div class="col-md-4 mb-2"><input v-model="editing.name" class="form-control" placeholder="Course name" /></div>
          <div class="col-md-3 mb-2"><input v-model="editing.class_name" class="form-control" placeholder="Class" /></div>
          <div class="col-md-5 mb-2"><input v-model="editing.description" class="form-control" placeholder="Description" /></div>
        </div>
        <div>
          <button class="btn btn-primary me-2" @click="save">Save</button>
          <button class="btn btn-secondary" @click="editing = null">Cancel</button>
        </div>
      </div>

      <div class="row mb-3">
        <div class="col-md-6"><input v-model="search" class="form-control" placeholder="Search..." /></div>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr><th>Course ID</th><th>Class</th><th>Course name</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="c in filtered" :key="c.code">
            <td>{{ c.code }}</td>
            <td>{{ c.class_name }}</td>
            <td>{{ c.name }}</td>
            <td>
              <button class="btn btn-sm btn-primary me-2" @click="edit(c)">Edit</button>
              <button class="btn btn-sm btn-danger" @click="remove(c)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  `
}
