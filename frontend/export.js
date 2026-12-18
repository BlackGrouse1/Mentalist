function reportText(query, summary, entries, answer) {
  const lines = [
    'Mentalist · ' + (query.demo ? 'ДЕМО · ' : '') + query.value,
    new Date().toISOString(), '', summary, '', 'Источники'
  ]
  for (const n of entries) {
    lines.push('', n.id + ' · ' + n.label, n.name || '',
      n.username || (query.mode === 'username' ? query.value : ''),
      n.url || '', n.description || 'Описание отсутствует')
  }
  if (answer) lines.push('', 'Гипотезы модели · проверьте по источникам', answer)
  return lines.join('\r\n')
}

if (typeof module !== 'undefined') module.exports = reportText
