const Slots = {
  props: ['role'],
  data() {
    return {
      slots: [], exams: [], showAdd: false, editing: null, search: '',
      exam_id: '', start_time: '', capacity: '',
      error: '', message: ''
    }
  },
  computed: {
    filtered() {
      return this.slots.filter(s =>
        matches(this.search, s.course_code, s.exam_name, s.examiner_name, s.exam_date, s.start_time))
    }
  },
  mounted() {
    this.load()
  },
  methods: {
    async load() {
      let res = await fetch('/api/slots')
      this.slots = await res.json()
      res = await fetch('/api/slots/exams')
      this.exams = await res.json()
    },
    async add() {
      this.error = ''
      this.message = ''
      const res = await fetch('/api/slots', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          exam_id: this.exam_id, start_time: this.start_time, capacity: this.capacity
        })
      })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
        this.exam_id = ''
        this.start_time = ''
        this.capacity = ''
        this.showAdd = false
        this.load()
      } else {
        this.error = data.error
      }
    },
    edit(slot) {
      this.editing = { ...slot }
      this.showAdd = false
      this.error = ''
      this.message = ''
    },
    async save() {
      const res = await fetch('/api/slots/' + this.editing.id, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          start_time: this.editing.start_time, capacity: this.editing.capacity
        })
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
    async toggle(slot) {
      this.error = ''
      const res = await fetch('/api/slots/' + slot.id + '/toggle', { method: 'POST' })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
        this.load()
      } else {
        this.error = data.error
      }
    },
    async remove(slot) {
      if (!confirm('Delete this slot? Students booked in it will be cancelled.')) return
      this.error = ''
      this.message = ''
      const res = await fetch('/api/slots/' + slot.id, { method: 'DELETE' })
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
        <h5>Slots</h5>
        <button class="btn btn-success" @click="showAdd = !showAdd; editing = null">Add Slot</button>
      </div>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <div v-if="showAdd" class="card card-body mb-3">
        <h6>New slot (it is on the exam date and lasts for the exam duration)</h6>
        <div class="row">
          <div class="col-md-6 mb-2">
            <select v-model="exam_id" class="form-select">
              <option value="">Select exam</option>
              <option v-for="e in exams" :key="e.id" :value="e.id">
                {{ e.course_code }} - {{ e.name }} ({{ e.exam_date }}, {{ e.duration }} min)
              </option>
            </select>
          </div>
          <div class="col-md-3 mb-2"><input v-model="start_time" type="time" class="form-control" /></div>
          <div class="col-md-3 mb-2"><input v-model="capacity" type="number" class="form-control" placeholder="Capacity" /></div>
        </div>
        <div>
          <button class="btn btn-primary me-2" @click="add">Add</button>
          <button class="btn btn-secondary" @click="showAdd = false">Cancel</button>
        </div>
      </div>

      <div v-if="editing" class="card card-body mb-3">
        <h6>Update slot: {{ editing.course_code }} - {{ editing.exam_name }} ({{ editing.exam_date }})</h6>
        <div class="row">
          <div class="col-md-3 mb-2"><input v-model="editing.start_time" type="time" class="form-control" /></div>
          <div class="col-md-3 mb-2"><input v-model="editing.capacity" type="number" class="form-control" placeholder="Capacity" /></div>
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
          <tr>
            <th>Course ID</th><th>Exam</th><th>Examiner</th><th>Date</th>
            <th>Time</th><th>Capacity</th><th>Booked</th><th>Booking</th><th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in filtered" :key="s.id">
            <td>{{ s.course_code }}</td>
            <td>{{ s.exam_name }}</td>
            <td>{{ s.examiner_name }}</td>
            <td>{{ s.exam_date }}</td>
            <td>{{ s.start_time }} - {{ s.end_time }}</td>
            <td>{{ s.capacity }}</td>
            <td>{{ s.booked }}</td>
            <td>{{ s.is_open ? 'Open' : 'Closed' }}</td>
            <td>
              <button class="btn btn-sm btn-primary me-2" @click="edit(s)">Update</button>
              <button v-if="role === 'Admin'" class="btn btn-sm btn-warning me-2" @click="toggle(s)">
                {{ s.is_open ? 'Close' : 'Open' }}
              </button>
              <button class="btn btn-sm btn-danger" @click="remove(s)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="slots.length === 0" class="text-muted">No slots yet.</p>
    </div>
  `
}
