const Students = {
  data() {
    return { students: [], editing: null, search: '', classFilter: '', error: '', message: '' }
  },
  computed: {
    classes() {
      return [...new Set(this.students.map(s => s.class_name))].sort()
    },
    filtered() {
      return this.students.filter(s =>
        (!this.classFilter || s.class_name === this.classFilter) &&
        matches(this.search, s.username, s.name, s.class_name, s.section, s.academic_year))
    }
  },
  mounted() {
    this.load()
  },
  methods: {
    async load() {
      const res = await fetch('/api/admin/students')
      this.students = await res.json()
    },
    edit(student) {
      this.editing = { ...student }
      this.error = ''
      this.message = ''
    },
    async save() {
      const res = await fetch('/api/admin/students/' + this.editing.id, {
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
    async remove(student) {
      if (!confirm('Delete student ' + student.username + '?')) return
      await fetch('/api/admin/students/' + student.id, { method: 'DELETE' })
      this.message = 'Student deleted'
      this.load()
    }
  },
  template: `
    <div class="container">
      <h5>Students</h5>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <div v-if="editing" class="card card-body mb-3">
        <h6>Update {{ editing.username }}</h6>
        <div class="row">
          <div class="col-md-4 mb-2"><input v-model="editing.name" class="form-control" placeholder="Name" /></div>
          <div class="col-md-2 mb-2"><input v-model="editing.class_name" class="form-control" placeholder="Class" /></div>
          <div class="col-md-2 mb-2"><input v-model="editing.section" class="form-control" placeholder="Section" /></div>
          <div class="col-md-2 mb-2"><input v-model="editing.academic_year" class="form-control" placeholder="Year" /></div>
          <div class="col-md-2 mb-2"><input v-model="editing.phone_no" class="form-control" placeholder="Phone" maxlength="10" /></div>
        </div>
        <div class="row">
          <div class="col-md-6 mb-2"><input v-model="editing.email" type="email" class="form-control" placeholder="Email" /></div>
        </div>
        <div>
          <button class="btn btn-primary me-2" @click="save">Save</button>
          <button class="btn btn-secondary" @click="editing = null">Cancel</button>
        </div>
      </div>

      <div class="row mb-3">
        <div class="col-md-6"><input v-model="search" class="form-control" placeholder="Search..." /></div>
        <div class="col-md-3">
          <select v-model="classFilter" class="form-select">
            <option value="">All classes</option>
            <option v-for="c in classes" :key="c" :value="c">Class {{ c }}</option>
          </select>
        </div>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr><th>Class</th><th>Section</th><th>Username</th><th>Name</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="s in filtered" :key="s.id">
            <td>{{ s.class_name }}</td>
            <td>{{ s.section }}</td>
            <td>{{ s.username }}</td>
            <td>{{ s.name }}</td>
            <td>
              <button class="btn btn-sm btn-primary me-2" @click="edit(s)">Update</button>
              <button class="btn btn-sm btn-danger" @click="remove(s)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  `
}
