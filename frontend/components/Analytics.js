const Analytics = {
  data() {
    return { empty: false }
  },
  created() {
    this.charts = []
  },
  async mounted() {
    const res = await fetch('/api/admin/analytics')
    const data = await res.json()
    if (!this.$refs.popular) return

    this.empty = data.trend.values.length === 0
    const counts = { beginAtZero: true, ticks: { precision: 0 } }

    this.charts.push(new Chart(this.$refs.popular, {
      type: 'bar',
      data: {
        labels: data.popular.labels,
        datasets: [{ label: 'Bookings', data: data.popular.values, backgroundColor: '#0d6efd' }]
      },
      options: { indexAxis: 'y', scales: { x: counts } }
    }))

    this.charts.push(new Chart(this.$refs.workload, {
      type: 'bar',
      data: {
        labels: data.workload.labels,
        datasets: [
          { label: 'Evaluated', data: data.workload.evaluated, backgroundColor: '#198754' },
          { label: 'Pending', data: data.workload.pending, backgroundColor: '#ffc107' }
        ]
      },
      options: { scales: { x: { stacked: true }, y: { stacked: true, ...counts } } }
    }))

    this.charts.push(new Chart(this.$refs.trend, {
      type: 'line',
      data: {
        labels: data.trend.labels,
        datasets: [{ label: 'Bookings made', data: data.trend.values, borderColor: '#dc3545', backgroundColor: '#dc3545', pointRadius: 5, tension: 0.2 }]
      },
      options: { maintainAspectRatio: false, scales: { y: counts } }
    }))
  },
  beforeUnmount() {
    this.charts.forEach(c => c.destroy())
  },
  template: `
    <div class="container">
      <h5 class="mb-3">Analytics</h5>
      <p v-if="empty" class="text-muted">No bookings yet, so the charts are empty.</p>

      <div class="row">
        <div class="col-md-6 mb-4">
          <div class="card card-body">
            <h6>Popular examinations (bookings)</h6>
            <canvas ref="popular"></canvas>
          </div>
        </div>
        <div class="col-md-6 mb-4">
          <div class="card card-body">
            <h6>Examiner workload</h6>
            <canvas ref="workload"></canvas>
          </div>
        </div>
      </div>
      <div class="row">
        <div class="col-md-12 mb-4">
          <div class="card card-body">
            <h6>Booking trend (bookings made per day)</h6>
            <div style="height: 300px"><canvas ref="trend"></canvas></div>
          </div>
        </div>
      </div>
    </div>
  `
}
