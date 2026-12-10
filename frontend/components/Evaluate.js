const Evaluate = {
  props: ['bookingId'],
  data() {
    return { info: null, marks: {}, remarks: '', error: '', message: '' }
  },
  async mounted() {
    const res = await fetch('/api/examiner/bookings/' + this.bookingId + '/evaluation')
    this.info = await res.json()
    this.remarks = this.info.remarks || ''
    this.info.rubrics.forEach(r => {
      this.marks[r.id] = r.marks_obtained === null ? '' : r.marks_obtained
    })
  },
  methods: {
    total() {
      return this.info.rubrics.reduce((sum, r) => sum + (Number(this.marks[r.id]) || 0), 0)
    },
    async save() {
      this.error = ''
      this.message = ''
      const res = await fetch('/api/examiner/bookings/' + this.bookingId + '/evaluation', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ marks: this.marks, remarks: this.remarks })
      })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
      } else {
        this.error = data.error
      }
    }
  },
  template: `
    <div v-if="info" style="max-width: 650px; margin: auto">
      <h5>Evaluate {{ info.username }} ({{ info.student_name }})</h5>
      <p>{{ info.course_name }} - {{ info.exam_name }}</p>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <table class="table table-bordered">
        <thead>
          <tr><th>Rubric</th><th>Max marks</th><th>Marks obtained</th></tr>
        </thead>
        <tbody>
          <tr v-for="r in info.rubrics" :key="r.id">
            <td>{{ r.name }}</td>
            <td>{{ r.max_marks }}</td>
            <td><input v-model="marks[r.id]" type="number" min="0" :max="r.max_marks" class="form-control" /></td>
          </tr>
        </tbody>
      </table>
      <p><b>Total: {{ total() }} / {{ info.total_marks }}</b></p>

      <label>Remarks (the student can see this)</label>
      <textarea v-model="remarks" class="form-control mb-3" rows="3"></textarea>

      <button class="btn btn-primary me-2" @click="save">Submit marks</button>
      <button class="btn btn-secondary" @click="$emit('back')">Back</button>
    </div>
  `
}
