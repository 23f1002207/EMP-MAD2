const Register = {
  data() {
    return {
      name: '', email: '', class_name: '', section: '', academic_year: '',
      phone_no: '', error: ''
    }
  },
  methods: {
    async register() {
      this.error = ''
      const res = await fetch('/api/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: this.name, email: this.email, class_name: this.class_name, section: this.section,
          academic_year: this.academic_year, phone_no: this.phone_no
        })
      })
      const data = await res.json()
      if (res.ok) {
        this.$emit('registered', data)
      } else {
        this.error = data.error
      }
    }
  },
  template: `
    <div>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>

      <input v-model="name" class="form-control mb-3" placeholder="Name" required />
      <input v-model="email" type="email" class="form-control mb-3" placeholder="Email (for exam reminders and results)" />
      <input v-model="class_name" class="form-control mb-3" placeholder="Class" required />
      <input v-model="section" class="form-control mb-3" placeholder="Section" />
      <input v-model="academic_year" class="form-control mb-3" placeholder="Academic year" />
      <input v-model="phone_no" class="form-control mb-3" placeholder="Phone number" maxlength="10" />
      <p class="text-muted">Your username is generated for you. Your password is the same as your username until you change it.</p>

      <button class="btn btn-primary w-100 mb-2" @click="register">Register</button>
      <button class="btn btn-link w-100" @click="$emit('back')">Back to login</button>
    </div>
  `
}
