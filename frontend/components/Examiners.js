const Examiners = {
  data() {
    return {
      examiners: [], editing: null, showAdd: false, search: '', deptFilter: '',
      name: '', contact_no: '', department: '', email: '',
      error: '', message: ''
    }
  },
  computed: {
    departments() {
      return [...new Set(this.examiners.map(e => e.department).filter(d => d))].sort()
    },
    filtered() {
      return this.examiners.filter(e =>
        (!this.deptFilter || e.department === this.deptFilter) &&
        matches(this.search, e.username, e.name, e.department, e.contact_no))
    }
  },
  mounted() {
    this.load()
  },
  methods: {
    async load() {
      const res = await fetch('/api/admin/examiners')
      this.examiners = await res.json()
    },
    async add() {
      this.error = ''
      this.message = ''
      const res = await fetch('/api/admin/examiners', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: this.name, contact_no: this.contact_no, department: this.department, email: this.email
        })
      })
      const data = await res.json()
      if (res.ok) {
        this.message = 'Examiner created. Username: ' + data.username + ', Password: ' + data.password
        this.name = ''
        this.contact_no = ''
        this.department = ''
        this.email = ''
        this.showAdd = false
        this.load()
      } else {
        this.error = data.error
      }
    },
    edit(examiner) {
      this.editing = { ...examiner }
      this.showAdd = false
      this.error = ''
      this.message = ''
    },
    async save() {
      const res = await fetch('/api/admin/examiners/' + this.editing.id, {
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
    async remove(examiner) {
      if (!confirm('Delete examiner ' + examiner.username + '?')) return
      await fetch('/api/admin/examiners/' + examiner.id, { method: 'DELETE' })
      this.message = 'Examiner deleted'
      this.load()
    }
  },
  template: `
    <div class="container">
      <div class="d-flex justify-content-between mb-3">
        <h5>Examiners</h5>
        <button class="btn btn-success" @click="showAdd = !showAdd; editing = null">Add Examiner</button>
      </div>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <div v-if="showAdd" class="card card-body mb-3">
        <h6>New examiner (password will be the same as the username)</h6>
        <div class="row">
          <div class="col-md-4 mb-2"><input v-model="name" class="form-control" placeholder="Name" /></div>
          <div class="col-md-4 mb-2"><input v-model="contact_no" class="form-control" placeholder="Contact no" /></div>
          <div class="col-md-4 mb-2"><input v-model="department" class="form-control" placeholder="Department" /></div>
        </div>
        <div class="row">
          <div class="col-md-6 mb-2"><input v-model="email" type="email" class="form-control" placeholder="Email" /></div>
        </div>
        <div>
          <button class="btn btn-primary me-2" @click="add">Add</button>
          <button class="btn btn-secondary" @click="showAdd = false">Cancel</button>
        </div>
      </div>

      <div v-if="editing" class="card card-body mb-3">
        <h6>Update {{ editing.username }}</h6>
        <div class="row">
          <div class="col-md-4 mb-2"><input v-model="editing.name" class="form-control" placeholder="Name" /></div>
          <div class="col-md-4 mb-2"><input v-model="editing.contact_no" class="form-control" placeholder="Contact no" /></div>
          <div class="col-md-4 mb-2"><input v-model="editing.department" class="form-control" placeholder="Department" /></div>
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
          <select v-model="deptFilter" class="form-select">
            <option value="">All departments</option>
            <option v-for="d in departments" :key="d" :value="d">{{ d }}</option>
          </select>
        </div>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr><th>Username</th><th>Name</th><th>Department</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="e in filtered" :key="e.id">
            <td>{{ e.username }}</td>
            <td>{{ e.name }}</td>
            <td>{{ e.department }}</td>
            <td>
              <button class="btn btn-sm btn-primary me-2" @click="edit(e)">Update</button>
              <button class="btn btn-sm btn-danger" @click="remove(e)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  `
}
