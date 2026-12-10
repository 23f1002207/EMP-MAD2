const Report = {
  data() {
    return { message: '', error: '' }
  },
  async mounted() {
    const res = await fetch('/api/student/report', { method: 'POST' })
    const data = await res.json()
    if (res.ok) {
      this.message = data.message
    } else {
      this.error = data.error
    }
  },
  template: `
    <div style="max-width: 450px; margin: auto">
      <h5>Report</h5>
      <div v-if="message" class="alert alert-success">{{ message }}</div>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
    </div>
  `
}
