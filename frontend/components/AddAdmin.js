const AddAdmin = {
  data() {
    return { name: '', contact: '', email: '', error: '' }
  },
  methods: {
    async add() {
      if (!confirm('Adding a new admin will remove you as admin and log you out. Continue?')) return
      this.error = ''
      const res = await fetch('/api/admin/admins', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: this.name, contact: this.contact, email: this.email })
      })
      const data = await res.json()
      if (res.ok) {
        this.$emit('added', data)
      } else {
        this.error = data.error
      }
    }
  },
  template: `
    <div style="max-width: 450px; margin: auto">
      <h5>Add admin</h5>
      <p class="text-muted">Only one admin can be active. The new admin replaces the current admin, who is logged out immediately.</p>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>

      <input v-model="name" class="form-control mb-3" placeholder="Name" required />
      <input v-model="contact" class="form-control mb-3" placeholder="Contact" />
      <input v-model="email" type="email" class="form-control mb-3" placeholder="Email" />

      <button class="btn btn-primary w-100" @click="add">Add admin</button>
    </div>
  `
}
