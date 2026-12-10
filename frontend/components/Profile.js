const Profile = {
  data() {
    return { profile: {}, error: '', message: '' }
  },
  mounted() {
    this.load()
  },
  methods: {
    async load() {
      const res = await fetch('/api/profile')
      this.profile = await res.json()
    },
    async save() {
      this.error = ''
      this.message = ''
      const res = await fetch('/api/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(this.profile)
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
    <div style="max-width: 450px; margin: auto">
      <h5>My profile</h5>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <label>Username</label>
      <input :value="profile.username" class="form-control mb-3" disabled />

      <label>Name</label>
      <input v-model="profile.name" class="form-control mb-3" required />

      <label>Email</label>
      <input v-model="profile.email" type="email" class="form-control mb-3" />

      <template v-if="profile.role === 'Admin'">
        <label>Contact</label>
        <input v-model="profile.contact" class="form-control mb-3" />
      </template>

      <template v-if="profile.role === 'Student'">
        <label>Class</label>
        <input v-model="profile.class_name" class="form-control mb-3" required />
        <label>Section</label>
        <input v-model="profile.section" class="form-control mb-3" />
        <label>Academic year</label>
        <input v-model="profile.academic_year" class="form-control mb-3" />
        <label>Phone number</label>
        <input v-model="profile.phone_no" class="form-control mb-3" maxlength="10" />
      </template>

      <template v-if="profile.role === 'Examiner'">
        <label>Contact no</label>
        <input v-model="profile.contact_no" class="form-control mb-3" />
        <label>Department</label>
        <input v-model="profile.department" class="form-control mb-3" />
      </template>

      <button class="btn btn-primary w-100" @click="save">Save</button>
    </div>
  `
}
