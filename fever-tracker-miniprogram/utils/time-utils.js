// 时间格式化工具

function formatTime(date) {
  if (typeof date === 'string') date = new Date(date);
  const h = String(date.getHours()).padStart(2, '0');
  const m = String(date.getMinutes()).padStart(2, '0');
  return `${h}:${m}`;
}

function formatDate(date) {
  if (typeof date === 'string') date = new Date(date);
  const y = date.getFullYear();
  const mo = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${mo}-${d}`;
}

function formatDateTime(date) {
  if (typeof date === 'string') date = new Date(date);
  return `${formatDate(date)} ${formatTime(date)}`;
}

function formatMonthDay(date) {
  if (typeof date === 'string') date = new Date(date);
  const m = date.getMonth() + 1;
  const d = date.getDate();
  return `${m}月${d}日`;
}

function formatRelativeTime(date) {
  if (typeof date === 'string') date = new Date(date);
  const now = new Date();
  const diffMs = now - date;
  const diffMin = Math.floor(diffMs / 60000);
  const diffHour = Math.floor(diffMs / 3600000);
  const diffDay = Math.floor(diffMs / 86400000);

  if (diffMin < 1) return '刚刚';
  if (diffMin < 60) return `${diffMin}分钟前`;
  if (diffHour < 24) return `${diffHour}小时前`;
  if (diffDay < 7) return `${diffDay}天前`;
  return formatMonthDay(date);
}

function getToday() {
  return formatDate(new Date());
}

function getDateRange(days) {
  const now = new Date();
  const from = new Date(now.getTime() - days * 86400000);
  return {
    from: formatDate(from),
    to: formatDate(now)
  };
}

function isToday(date) {
  if (typeof date === 'string') date = new Date(date);
  return formatDate(date) === formatDate(new Date());
}

function isYesterday(date) {
  if (typeof date === 'string') date = new Date(date);
  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  return formatDate(date) === formatDate(yesterday);
}

// 按日期分组
function groupByDate(records, dateKey = 'record_time') {
  const groups = {};
  for (const record of records) {
    const date = formatDate(new Date(record[dateKey]));
    if (!groups[date]) groups[date] = [];
    groups[date].push(record);
  }
  // 按日期降序
  const sortedKeys = Object.keys(groups).sort((a, b) => b.localeCompare(a));
  return sortedKeys.map(key => ({ date: key, records: groups[key] }));
}

module.exports = {
  formatTime,
  formatDate,
  formatDateTime,
  formatMonthDay,
  formatRelativeTime,
  getToday,
  getDateRange,
  isToday,
  isYesterday,
  groupByDate
};
