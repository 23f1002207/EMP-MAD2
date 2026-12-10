const matches = (text, ...values) =>
  values.join(' ').toLowerCase().includes((text || '').trim().toLowerCase())
