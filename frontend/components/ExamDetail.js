const ExamDetail = {
  props: ['exam'],
  template: `
    <div class="card card-body mb-3">
      <div class="d-flex justify-content-between">
        <h6>{{ exam.name }} ({{ exam.course_code }})</h6>
        <button class="btn btn-sm btn-secondary" @click="$emit('close')">Close</button>
      </div>
      <p class="mb-1"><b>Course:</b> {{ exam.course_name }} | <b>Class:</b> {{ exam.class_name }}</p>
      <p class="mb-1"><b>Type:</b> {{ exam.type }} | <b>Duration:</b> {{ exam.duration }} min | <b>Max marks:</b> {{ exam.marks }}</p>
      <p class="mb-1"><b>Examiner:</b> {{ exam.examiner_name }}</p>
      <p class="mb-1"><b>Slot creation date:</b> {{ exam.slot_creation_date }}</p>
      <p class="mb-1"><b>Slot booking:</b> {{ exam.booking_start_date }} to {{ exam.booking_end_date }}</p>
      <p class="mb-1"><b>Exam date:</b> {{ exam.exam_date }}</p>
      <p class="mb-3"><b>Instructions:</b> {{ exam.instructions || 'None' }}</p>

      <b>Rubrics</b>
      <table class="table table-bordered table-sm mt-2 mb-0">
        <thead>
          <tr><th>Name</th><th>Max marks</th><th>Weightage (%)</th><th>Description</th></tr>
        </thead>
        <tbody>
          <tr v-for="r in exam.rubrics" :key="r.id">
            <td>{{ r.name }}</td>
            <td>{{ r.max_marks }}</td>
            <td>{{ r.weightage }}</td>
            <td>{{ r.description }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  `
}
