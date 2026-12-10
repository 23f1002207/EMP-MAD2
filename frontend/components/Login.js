const Login = {
  props: ['notice'],
  data() {
    return { username: '', password: '', error: '' }
  },
  methods: {
    async login() {
      const res = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: this.username, password: this.password })
      })
      const data = await res.json()
      if (res.ok) {
        this.$emit('loggedin', data)
      } else {
        this.error = data.error
      }
    }
  },
  template: `
    <div>
      <div v-if="notice" class="alert alert-success">{{ notice }}</div>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>

      <input v-model="username" class="form-control mb-3" placeholder="Username" required />
      <input v-model="password" type="password" class="form-control mb-3" placeholder="Password" required />

      <button class="btn btn-primary w-100 mb-2" @click="login">Login</button>
      <button class="btn btn-link w-100" @click="$emit('register')">New user</button>
    </div>
  `
}
