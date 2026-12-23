const express = require('express');
const prisma = require('../lib/prisma');
const { requireAuth, requireAdmin } = require('../middleware/auth');
const { toInt, toDecimal, toDate, dateString, gradeForPercentage } = require('../lib/helpers');

const router = express.Router();
router.use(requireAuth);

function text(value) {
  return String(value || '').trim();
}

function bool(value) {
  return value === 'on' || value === 'true' || value === '1';
}

function namedUser(user) {
  return `${user.firstName} ${user.lastName}`.trim() || user.username;
}

function userOptions(users) {
  return users.map((user) => ({ value: user.id, label: namedUser(user) }));
}

function optionList(items, label = 'name') {
  return items.map((item) => ({ value: item.id, label: item[label] }));
}

async function handleDelete(model, id, redirectUrl, res, next) {
  try {
    await model.delete({ where: { id } });
    res.redirect(redirectUrl);
  } catch (error) {
    next(error);
  }
}

router.get('/academic-years', requireAdmin, async (req, res, next) => {
  try {
    const items = await prisma.academicYear.findMany({ orderBy: [{ isActive: 'desc' }, { name: 'desc' }] });
    res.render('crud', {
      title: 'Academic Years',
      modelName: 'Academic Year',
      createAction: '/academic-years',
      columns: [
        { key: 'name', label: 'Name' },
        { key: 'startDate', label: 'Start date' },
        { key: 'endDate', label: 'End date' },
        { key: 'isActive', label: 'Active' },
      ],
      fields: [
        { name: 'name', label: 'Academic year', type: 'text', required: true },
        { name: 'startDate', label: 'Start date', type: 'date' },
        { name: 'endDate', label: 'End date', type: 'date' },
        { name: 'isActive', label: 'Active', type: 'checkbox' },
      ],
      items: items.map((item) => ({
        ...item,
        startDate: dateString(item.startDate),
        endDate: dateString(item.endDate),
        isActive: item.isActive ? 'Yes' : 'No',
      })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/academic-years', requireAdmin, async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.academicYear, id, '/academic-years', res, next);
    const active = bool(req.body.isActive);
    if (active) await prisma.academicYear.updateMany({ where: { isActive: true }, data: { isActive: false } });
    const data = {
      name: text(req.body.name),
      startDate: toDate(req.body.startDate),
      endDate: toDate(req.body.endDate),
      isActive: active,
      createdById: req.user.id,
    };
    if (!data.name) throw new Error('Academic year name is required.');
    if (req.body.action === 'update') {
      await prisma.academicYear.update({ where: { id }, data });
    } else {
      await prisma.academicYear.create({ data });
    }
    res.redirect('/academic-years');
  } catch (error) {
    next(error);
  }
});

router.get('/terms', requireAdmin, async (req, res, next) => {
  try {
    const [terms, years] = await Promise.all([
      prisma.term.findMany({ orderBy: [{ academicYearId: 'asc' }, { order: 'asc' }] }),
      prisma.academicYear.findMany({ orderBy: { name: 'desc' } }),
    ]);
    const yearMap = new Map(years.map((year) => [year.id, year]));
    res.render('crud', {
      title: 'Terms',
      modelName: 'Term',
      createAction: '/terms',
      columns: [
        { key: 'name', label: 'Term' },
        { key: 'academicYearName', label: 'Academic year' },
        { key: 'startDate', label: 'Start date' },
        { key: 'endDate', label: 'End date' },
        { key: 'order', label: 'Order' },
        { key: 'isActive', label: 'Active' },
      ],
      fields: [
        { name: 'name', label: 'Term name', type: 'text', required: true },
        { name: 'academicYearId', label: 'Academic year', type: 'select', required: true, options: optionList(years) },
        { name: 'startDate', label: 'Start date', type: 'date' },
        { name: 'endDate', label: 'End date', type: 'date' },
        { name: 'order', label: 'Order', type: 'number', value: 1 },
        { name: 'isActive', label: 'Active', type: 'checkbox' },
      ],
      items: terms.map((item) => ({
        ...item,
        academicYearName: yearMap.get(item.academicYearId)?.name || '-',
        startDate: dateString(item.startDate),
        endDate: dateString(item.endDate),
        isActive: item.isActive ? 'Yes' : 'No',
      })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/terms', requireAdmin, async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.term, id, '/terms', res, next);
    const active = bool(req.body.isActive);
    if (active) await prisma.term.updateMany({ where: { isActive: true }, data: { isActive: false } });
    const data = {
      name: text(req.body.name),
      academicYearId: toInt(req.body.academicYearId),
      startDate: toDate(req.body.startDate),
      endDate: toDate(req.body.endDate),
      order: toInt(req.body.order) || 1,
      isActive: active,
      createdById: req.user.id,
    };
    if (!data.name || !data.academicYearId) throw new Error('Term name and academic year are required.');
    if (req.body.action === 'update') await prisma.term.update({ where: { id }, data });
    else await prisma.term.create({ data });
    res.redirect('/terms');
  } catch (error) {
    next(error);
  }
});

router.get('/subjects', requireAdmin, async (req, res, next) => {
  try {
    const items = await prisma.subject.findMany({ orderBy: { name: 'asc' } });
    res.render('crud', {
      title: 'Subjects',
      modelName: 'Subject',
      createAction: '/subjects',
      columns: [{ key: 'name', label: 'Subject' }, { key: 'code', label: 'Code' }, { key: 'isActive', label: 'Active' }],
      fields: [
        { name: 'name', label: 'Subject name', type: 'text', required: true },
        { name: 'code', label: 'Code', type: 'text' },
        { name: 'description', label: 'Description', type: 'textarea' },
        { name: 'isActive', label: 'Active', type: 'checkbox' },
      ],
      items: items.map((item) => ({ ...item, isActive: item.isActive ? 'Yes' : 'No' })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/subjects', requireAdmin, async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.subject, id, '/subjects', res, next);
    const data = {
      name: text(req.body.name),
      code: text(req.body.code) || null,
      description: text(req.body.description),
      isActive: bool(req.body.isActive),
      createdById: req.user.id,
    };
    if (!data.name) throw new Error('Subject name is required.');
    if (req.body.action === 'update') await prisma.subject.update({ where: { id }, data });
    else await prisma.subject.create({ data });
    res.redirect('/subjects');
  } catch (error) {
    next(error);
  }
});

router.get('/class-subjects', requireAdmin, async (req, res, next) => {
  try {
    const [items, classes, subjects, teachers, terms] = await Promise.all([
      prisma.classSubject.findMany({ orderBy: [{ schoolClassId: 'asc' }, { subjectId: 'asc' }] }),
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
      prisma.subject.findMany({ orderBy: { name: 'asc' } }),
      prisma.user.findMany({ where: { role: 'TEACHER', isActive: true }, orderBy: { username: 'asc' } }),
      prisma.term.findMany({ orderBy: { name: 'asc' } }),
    ]);
    const maps = {
      class: new Map(classes.map((item) => [item.id, item.name])),
      subject: new Map(subjects.map((item) => [item.id, item.name])),
      teacher: new Map(teachers.map((item) => [item.id, namedUser(item)])),
      term: new Map(terms.map((item) => [item.id, item.name])),
    };
    res.render('crud', {
      title: 'Class Subjects',
      modelName: 'Class Subject',
      createAction: '/class-subjects',
      columns: [
        { key: 'className', label: 'Class' }, { key: 'subjectName', label: 'Subject' },
        { key: 'teacherName', label: 'Teacher' }, { key: 'termName', label: 'Term' },
      ],
      fields: [
        { name: 'schoolClassId', label: 'Class', type: 'select', required: true, options: optionList(classes) },
        { name: 'subjectId', label: 'Subject', type: 'select', required: true, options: optionList(subjects) },
        { name: 'teacherId', label: 'Teacher', type: 'select', options: userOptions(teachers) },
        { name: 'termId', label: 'Term', type: 'select', options: optionList(terms) },
      ],
      items: items.map((item) => ({
        ...item,
        className: maps.class.get(item.schoolClassId) || '-',
        subjectName: maps.subject.get(item.subjectId) || '-',
        teacherName: maps.teacher.get(item.teacherId) || '-',
        termName: maps.term.get(item.termId) || '-',
      })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/class-subjects', requireAdmin, async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.classSubject, id, '/class-subjects', res, next);
    const data = {
      schoolClassId: toInt(req.body.schoolClassId),
      subjectId: toInt(req.body.subjectId),
      teacherId: toInt(req.body.teacherId),
      termId: toInt(req.body.termId),
      createdById: req.user.id,
    };
    if (!data.schoolClassId || !data.subjectId) throw new Error('Class and subject are required.');
    if (req.body.action === 'update') await prisma.classSubject.update({ where: { id }, data });
    else await prisma.classSubject.create({ data });
    res.redirect('/class-subjects');
  } catch (error) {
    next(error);
  }
});

router.get('/notes', async (req, res, next) => {
  try {
    const [items, subjects] = await Promise.all([
      prisma.note.findMany({ orderBy: { id: 'desc' } }),
      prisma.subject.findMany({ orderBy: { name: 'asc' } }),
    ]);
    const subjectMap = new Map(subjects.map((item) => [item.id, item.name]));
    res.render('crud', {
      title: 'Notes',
      modelName: 'Note',
      createAction: '/notes',
      columns: [
        { key: 'title', label: 'Title' },
        { key: 'subjectName', label: 'Subject' },
        { key: 'description', label: 'Description' },
        { key: 'resourceUrl', label: 'Resource' },
      ],
      fields: [
        { name: 'title', label: 'Title', type: 'text', required: true },
        { name: 'subjectId', label: 'Subject', type: 'select', options: optionList(subjects) },
        { name: 'description', label: 'Description', type: 'textarea' },
        { name: 'resourceUrl', label: 'Resource URL', type: 'url' },
      ],
      items: items.map((item) => ({ ...item, subjectName: subjectMap.get(item.subjectId) || 'General' })),
      canManage: req.user.role === 'ADMIN' || req.user.isSuperuser,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/notes', async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.note, id, '/notes', res, next);
    const data = {
      title: text(req.body.title),
      subjectId: toInt(req.body.subjectId),
      description: text(req.body.description),
      resourceUrl: text(req.body.resourceUrl),
      createdById: req.user.id,
    };
    if (!data.title) throw new Error('Title is required.');
    if (req.body.action === 'update') await prisma.note.update({ where: { id }, data });
    else await prisma.note.create({ data });
    res.redirect('/notes');
  } catch (error) {
    next(error);
  }
});

router.get('/exams', async (req, res, next) => {
  try {
    const [items, subjects, classes, terms] = await Promise.all([
      prisma.exam.findMany({ orderBy: { id: 'desc' } }),
      prisma.subject.findMany({ orderBy: { name: 'asc' } }),
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
      prisma.term.findMany({ orderBy: { name: 'asc' } }),
    ]);
    const subjectMap = new Map(subjects.map((item) => [item.id, item.name]));
    const classMap = new Map(classes.map((item) => [item.id, item.name]));
    const termMap = new Map(terms.map((item) => [item.id, item.name]));
    res.render('crud', {
      title: 'Exams',
      modelName: 'Exam',
      createAction: '/exams',
      columns: [
        { key: 'title', label: 'Title' }, { key: 'subjectName', label: 'Subject' },
        { key: 'className', label: 'Class' }, { key: 'termName', label: 'Term' },
        { key: 'examDate', label: 'Date' }, { key: 'status', label: 'Status' },
      ],
      fields: [
        { name: 'title', label: 'Title', type: 'text', required: true },
        { name: 'subjectId', label: 'Subject', type: 'select', options: optionList(subjects) },
        { name: 'schoolClassId', label: 'Class', type: 'select', options: optionList(classes) },
        { name: 'termId', label: 'Term', type: 'select', options: optionList(terms) },
        { name: 'examDate', label: 'Exam date', type: 'date' },
        { name: 'durationMinutes', label: 'Duration (minutes)', type: 'number', value: 60 },
        { name: 'status', label: 'Status', type: 'select', options: ['DRAFT', 'SCHEDULED', 'COMPLETED'].map((value) => ({ value, label: value })) },
        { name: 'instructions', label: 'Instructions', type: 'textarea' },
      ],
      items: items.map((item) => ({
        ...item,
        subjectName: subjectMap.get(item.subjectId) || '-',
        className: classMap.get(item.schoolClassId) || '-',
        termName: termMap.get(item.termId) || '-',
        examDate: dateString(item.examDate),
      })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/exams', async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.exam, id, '/exams', res, next);
    const data = {
      title: text(req.body.title),
      subjectId: toInt(req.body.subjectId),
      schoolClassId: toInt(req.body.schoolClassId),
      termId: toInt(req.body.termId),
      examDate: toDate(req.body.examDate),
      durationMinutes: toInt(req.body.durationMinutes) || 60,
      status: text(req.body.status) || 'DRAFT',
      instructions: text(req.body.instructions),
      createdById: req.user.id,
    };
    if (!data.title) throw new Error('Title is required.');
    if (req.body.action === 'update') await prisma.exam.update({ where: { id }, data });
    else await prisma.exam.create({ data });
    res.redirect('/exams');
  } catch (error) {
    next(error);
  }
});

router.get('/attendance', async (req, res, next) => {
  try {
    const [items, students, classes, terms] = await Promise.all([
      prisma.attendance.findMany({ orderBy: { date: 'desc' } }),
      prisma.student.findMany({ orderBy: { lastName: 'asc' } }),
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
      prisma.term.findMany({ orderBy: { name: 'asc' } }),
    ]);
    const studentMap = new Map(students.map((item) => [item.id, `${item.firstName} ${item.lastName}`]));
    const classMap = new Map(classes.map((item) => [item.id, item.name]));
    const termMap = new Map(terms.map((item) => [item.id, item.name]));
    res.render('crud', {
      title: 'Attendance',
      modelName: 'Attendance',
      createAction: '/attendance',
      columns: [
        { key: 'studentName', label: 'Learner' }, { key: 'className', label: 'Class' },
        { key: 'date', label: 'Date' }, { key: 'status', label: 'Status' }, { key: 'remarks', label: 'Remarks' },
      ],
      fields: [
        { name: 'studentId', label: 'Learner', type: 'select', required: true, options: students.map((item) => ({ value: item.id, label: `${item.firstName} ${item.lastName}` })) },
        { name: 'schoolClassId', label: 'Class', type: 'select', required: true, options: optionList(classes) },
        { name: 'termId', label: 'Term', type: 'select', options: optionList(terms) },
        { name: 'date', label: 'Date', type: 'date', required: true },
        { name: 'status', label: 'Status', type: 'select', required: true, options: ['PRESENT', 'ABSENT', 'LATE', 'EXCUSED'].map((value) => ({ value, label: value })) },
        { name: 'remarks', label: 'Remarks', type: 'text' },
      ],
      items: items.map((item) => ({
        ...item,
        studentName: studentMap.get(item.studentId) || '-',
        className: classMap.get(item.schoolClassId) || '-',
        date: dateString(item.date),
      })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/attendance', async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.attendance, id, '/attendance', res, next);
    const data = {
      studentId: toInt(req.body.studentId),
      schoolClassId: toInt(req.body.schoolClassId),
      termId: toInt(req.body.termId),
      date: toDate(req.body.date),
      status: text(req.body.status),
      remarks: text(req.body.remarks),
      createdById: req.user.id,
    };
    if (!data.studentId || !data.schoolClassId || !data.date || !data.status) throw new Error('Learner, class, date and status are required.');
    if (req.body.action === 'update') await prisma.attendance.update({ where: { id }, data });
    else await prisma.attendance.create({ data });
    res.redirect('/attendance');
  } catch (error) {
    next(error);
  }
});

router.get('/attendance/register', (req, res) => {
  res.redirect('/attendance');
});

router.get('/marks', async (req, res, next) => {
  try {
    const [items, students, subjects, classes, terms] = await Promise.all([
      prisma.mark.findMany({ orderBy: { id: 'desc' } }),
      prisma.student.findMany({ orderBy: { lastName: 'asc' } }),
      prisma.subject.findMany({ orderBy: { name: 'asc' } }),
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
      prisma.term.findMany({ orderBy: { name: 'asc' } }),
    ]);
    const studentMap = new Map(students.map((item) => [item.id, `${item.firstName} ${item.lastName}`]));
    const subjectMap = new Map(subjects.map((item) => [item.id, item.name]));
    const classMap = new Map(classes.map((item) => [item.id, item.name]));
    const termMap = new Map(terms.map((item) => [item.id, item.name]));
    res.render('crud', {
      title: 'Marks',
      modelName: 'Mark',
      createAction: '/marks',
      columns: [
        { key: 'studentName', label: 'Learner' }, { key: 'subjectName', label: 'Subject' },
        { key: 'className', label: 'Class' }, { key: 'termName', label: 'Term' },
        { key: 'assessmentName', label: 'Assessment' }, { key: 'scoreDisplay', label: 'Score' }, { key: 'grade', label: 'Grade' },
      ],
      fields: [
        { name: 'studentId', label: 'Learner', type: 'select', required: true, options: students.map((item) => ({ value: item.id, label: `${item.firstName} ${item.lastName}` })) },
        { name: 'subjectId', label: 'Subject', type: 'select', required: true, options: optionList(subjects) },
        { name: 'schoolClassId', label: 'Class', type: 'select', options: optionList(classes) },
        { name: 'termId', label: 'Term', type: 'select', options: optionList(terms) },
        { name: 'assessmentName', label: 'Assessment', type: 'text', required: true },
        { name: 'score', label: 'Score', type: 'number', step: '0.01', required: true },
        { name: 'maxScore', label: 'Maximum score', type: 'number', step: '0.01', value: 100, required: true },
        { name: 'remarks', label: 'Remarks', type: 'text' },
      ],
      items: items.map((item) => ({
        ...item,
        studentName: studentMap.get(item.studentId) || '-',
        subjectName: subjectMap.get(item.subjectId) || '-',
        className: classMap.get(item.schoolClassId) || '-',
        termName: termMap.get(item.termId) || '-',
        scoreDisplay: `${item.score}/${item.maxScore}`,
      })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/marks', async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.mark, id, '/marks', res, next);
    const score = toDecimal(req.body.score);
    const maxScore = toDecimal(req.body.maxScore) || 100;
    if (score === null || score > maxScore) throw new Error('Score must be a valid number no greater than maximum score.');
    const data = {
      studentId: toInt(req.body.studentId),
      subjectId: toInt(req.body.subjectId),
      schoolClassId: toInt(req.body.schoolClassId),
      termId: toInt(req.body.termId),
      assessmentName: text(req.body.assessmentName),
      score,
      maxScore,
      grade: gradeForPercentage((score / maxScore) * 100),
      remarks: text(req.body.remarks),
      createdById: req.user.id,
    };
    if (!data.studentId || !data.subjectId || !data.assessmentName) throw new Error('Learner, subject and assessment are required.');
    if (req.body.action === 'update') await prisma.mark.update({ where: { id }, data });
    else await prisma.mark.create({ data });
    res.redirect('/marks');
  } catch (error) {
    next(error);
  }
});

router.get('/marks/register', (req, res) => {
  res.redirect('/marks');
});

router.get('/marks/student', (req, res) => {
  res.redirect('/marks');
});

router.get('/payments', requireAdmin, async (req, res, next) => {
  try {
    const [items, students, terms] = await Promise.all([
      prisma.payment.findMany({ orderBy: { id: 'desc' } }),
      prisma.student.findMany({ orderBy: { lastName: 'asc' } }),
      prisma.term.findMany({ orderBy: { name: 'asc' } }),
    ]);
    const studentMap = new Map(students.map((item) => [item.id, `${item.firstName} ${item.lastName}`]));
    const termMap = new Map(terms.map((item) => [item.id, item.name]));
    res.render('crud', {
      title: 'Payments',
      modelName: 'Payment',
      createAction: '/payments',
      columns: [
        { key: 'studentName', label: 'Learner' }, { key: 'amount', label: 'Amount' },
        { key: 'termName', label: 'Term' }, { key: 'paymentDate', label: 'Date' }, { key: 'status', label: 'Status' },
      ],
      fields: [
        { name: 'studentId', label: 'Learner', type: 'select', required: true, options: students.map((item) => ({ value: item.id, label: `${item.firstName} ${item.lastName}` })) },
        { name: 'termId', label: 'Term', type: 'select', options: optionList(terms) },
        { name: 'amount', label: 'Amount', type: 'number', step: '0.01', required: true },
        { name: 'paymentDate', label: 'Payment date', type: 'date' },
        { name: 'method', label: 'Method', type: 'text' },
        { name: 'reference', label: 'Reference', type: 'text' },
        { name: 'status', label: 'Status', type: 'select', required: true, options: ['PENDING', 'PAID', 'PARTIAL', 'OVERDUE'].map((value) => ({ value, label: value })) },
        { name: 'notes', label: 'Notes', type: 'textarea' },
      ],
      items: items.map((item) => ({
        ...item,
        studentName: studentMap.get(item.studentId) || '-',
        termName: termMap.get(item.termId) || '-',
        paymentDate: dateString(item.paymentDate),
      })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/payments', requireAdmin, async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.payment, id, '/payments', res, next);
    const amount = toDecimal(req.body.amount);
    const data = {
      studentId: toInt(req.body.studentId),
      termId: toInt(req.body.termId),
      amount,
      paymentDate: toDate(req.body.paymentDate),
      method: text(req.body.method),
      reference: text(req.body.reference),
      status: text(req.body.status),
      notes: text(req.body.notes),
      createdById: req.user.id,
    };
    if (!data.studentId || amount === null) throw new Error('Learner and amount are required.');
    if (req.body.action === 'update') await prisma.payment.update({ where: { id }, data });
    else await prisma.payment.create({ data });
    res.redirect('/payments');
  } catch (error) {
    next(error);
  }
});

router.get('/reports', async (req, res, next) => {
  try {
    const [items, students, classes, terms] = await Promise.all([
      prisma.report.findMany({ orderBy: { id: 'desc' } }),
      prisma.student.findMany({ orderBy: { lastName: 'asc' } }),
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
      prisma.term.findMany({ orderBy: { name: 'asc' } }),
    ]);
    const studentMap = new Map(students.map((item) => [item.id, `${item.firstName} ${item.lastName}`]));
    const classMap = new Map(classes.map((item) => [item.id, item.name]));
    const termMap = new Map(terms.map((item) => [item.id, item.name]));
    res.render('crud', {
      title: 'Reports',
      modelName: 'Report',
      createAction: '/reports',
      columns: [
        { key: 'title', label: 'Title' }, { key: 'reportType', label: 'Type' },
        { key: 'studentName', label: 'Learner' }, { key: 'className', label: 'Class' },
        { key: 'termName', label: 'Term' }, { key: 'summary', label: 'Summary' },
      ],
      fields: [
        { name: 'title', label: 'Title', type: 'text', required: true },
        { name: 'reportType', label: 'Type', type: 'select', required: true, options: ['ACADEMIC', 'ATTENDANCE', 'FINANCIAL', 'GENERAL'].map((value) => ({ value, label: value })) },
        { name: 'studentId', label: 'Learner', type: 'select', options: students.map((item) => ({ value: item.id, label: `${item.firstName} ${item.lastName}` })) },
        { name: 'schoolClassId', label: 'Class', type: 'select', options: optionList(classes) },
        { name: 'termId', label: 'Term', type: 'select', options: optionList(terms) },
        { name: 'periodStart', label: 'Period start', type: 'date' },
        { name: 'periodEnd', label: 'Period end', type: 'date' },
        { name: 'summary', label: 'Summary', type: 'textarea', required: true },
        { name: 'fileUrl', label: 'File URL', type: 'url' },
      ],
      items: items.map((item) => ({
        ...item,
        studentName: studentMap.get(item.studentId) || '-',
        className: classMap.get(item.schoolClassId) || '-',
        termName: termMap.get(item.termId) || '-',
      })),
      canManage: true,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/reports', async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') return handleDelete(prisma.report, id, '/reports', res, next);
    const data = {
      title: text(req.body.title),
      reportType: text(req.body.reportType),
      studentId: toInt(req.body.studentId),
      schoolClassId: toInt(req.body.schoolClassId),
      termId: toInt(req.body.termId),
      periodStart: toDate(req.body.periodStart),
      periodEnd: toDate(req.body.periodEnd),
      summary: text(req.body.summary),
      fileUrl: text(req.body.fileUrl),
      createdById: req.user.id,
    };
    if (!data.title || !data.reportType || !data.summary) throw new Error('Title, type and summary are required.');
    if (req.body.action === 'update') await prisma.report.update({ where: { id }, data });
    else await prisma.report.create({ data });
    res.redirect('/reports');
  } catch (error) {
    next(error);
  }
});

router.get('/reports/card', async (req, res, next) => {
  try {
    const [students, classes, terms] = await Promise.all([
      prisma.student.findMany({ orderBy: { lastName: 'asc' } }),
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
      prisma.term.findMany({ orderBy: { name: 'asc' } }),
    ]);
    res.render('report-card', { title: 'Report Cards', students, classes, terms });
  } catch (error) {
    next(error);
  }
});

router.get('/marks/gradebook', async (req, res, next) => {
  try {
    const marks = await prisma.mark.findMany({ orderBy: { id: 'desc' } });
    res.render('gradebook', { title: 'Gradebook', marks });
  } catch (error) {
    next(error);
  }
});

router.get('/marks/gradebook/export', async (req, res, next) => {
  try {
    const marks = await prisma.mark.findMany({ orderBy: { id: 'desc' } });
    const rows = ['Assessment,Score,Maximum,Grade'];
    marks.forEach((mark) => {
      rows.push([
        `"${mark.assessmentName.replaceAll('"', '""')}"`,
        mark.score,
        mark.maxScore,
        mark.grade,
      ].join(','));
    });
    res.setHeader('Content-Type', 'text/csv');
    res.setHeader('Content-Disposition', 'attachment; filename="gradebook.csv"');
    res.send(rows.join('\n'));
  } catch (error) {
    next(error);
  }
});

module.exports = router;
