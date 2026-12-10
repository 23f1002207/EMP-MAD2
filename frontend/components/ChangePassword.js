const ChangePassword = {
  data() {
    return { old_password: '', new_password: '', confirm_password: '', error: '', message: '' }
  },
  methods: {
    async change() {
      this.error = ''
      this.message = ''
      const res = await fetch('/api/change-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          old_password: this.old_password,
          new_password: this.new_password,
          confirm_password: this.confirm_password
        })
      })
      const data = await res.json()
      if (res.ok) {
        this.message = data.message
        this.old_password = ''
        this.new_password = ''
        this.confirm_password = ''
      } else {
        this.error = data.error
      }
    }
  },
  template: `
    <div style="max-width: 450px; margin: auto">
      <h5>Change password</h5>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <input v-model="old_password" type="password" class="form-control mb-3" placeholder="Current password" required />
      <input v-model="new_password" type="password" class="form-control mb-3" placeholder="New password" required />
      <input v-model="confirm_password" type="password" class="form-control mb-3" placeholder="Confirm new password" required />

      <button class="btn btn-primary w-100" @click="change">Change password</button>
    </div>
  `
}
