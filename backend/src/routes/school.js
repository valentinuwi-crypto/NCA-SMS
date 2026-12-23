const express = require('express');
const prisma = require('../lib/prisma');
const { requireAuth, requireAdmin } = require('../middleware/auth');
const { toInt, toDate, dateString } = require('../lib/helpers');

const router = express.Router();
router.use(requireAuth);

function toText(value) {
  return String(value || '').trim();
}

function renderError(res, error) {
  return res.status(400).render('error', {
    title: 'Unable to save record',
    message: error.message || 'Please check the submitted values.',
  });
}

router.get('/students', (req, res) => {
  res.render('students', { title: 'Students & Classes' });
});

router.get('/students/classes', async (req, res, next) => {
  try {
    const [classes, teachers, students] = await Promise.all([
      prisma.schoolClass.findMany({
        orderBy: [{ gradeLevel: 'asc' }, { name: 'asc' }],
      }),
      prisma.user.findMany({
        where: { role: 'TEACHER', isActive: true },
        orderBy: [{ firstName: 'asc' }, { lastName: 'asc' }],
      }),
      prisma.student.findMany({
        where: { schoolClassId: { not: null } },
        select: { schoolClassId: true },
      }),
    ]);
    const teacherMap = new Map(teachers.map((teacher) => [teacher.id, teacher]));
    const counts = new Map();
    students.forEach((student) => {
      counts.set(student.schoolClassId, (counts.get(student.schoolClassId) || 0) + 1);
    });

    res.render('crud', {
      title: 'Classes',
      modelName: 'Class',
      createAction: '/students/classes',
      columns: [
        { key: 'name', label: 'Class' },
        { key: 'gradeLevel', label: 'Grade' },
        { key: 'section', label: 'Section' },
        { key: 'displayTeacher', label: 'Class Teacher' },
        { key: 'capacity', label: 'Capacity' },
        { key: 'studentCount', label: 'Learners' },
      ],
      fields: [
        { name: 'name', label: 'Class name', type: 'text', required: true },
        { name: 'gradeLevel', label: 'Grade level', type: 'text' },
        { name: 'section', label: 'Section', type: 'text' },
        {
          name: 'classTeacherId',
          label: 'Class teacher',
          type: 'select',
          options: teachers.map((teacher) => ({
            value: teacher.id,
            label: `${teacher.firstName} ${teacher.lastName}`.trim() || teacher.username,
          })),
        },
        { name: 'capacity', label: 'Capacity', type: 'number', min: 1, value: 40 },
      ],
      items: classes.map((item) => ({
        ...item,
        displayTeacher: item.classTeacherId
          ? `${teacherMap.get(item.classTeacherId)?.firstName || ''} ${teacherMap.get(item.classTeacherId)?.lastName || ''}`.trim() ||
            teacherMap.get(item.classTeacherId)?.username ||
            '-'
          : '-',
        studentCount: counts.get(item.id) || 0,
      })),
      canManage: req.user.role === 'ADMIN' || req.user.isSuperuser,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/students/classes', requireAdmin, async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') {
      await prisma.schoolClass.delete({ where: { id } });
      return res.redirect('/students/classes');
    }

    const data = {
      name: toText(req.body.name),
      gradeLevel: toText(req.body.gradeLevel),
      section: toText(req.body.section),
      capacity: toInt(req.body.capacity) || 40,
      classTeacherId: toInt(req.body.classTeacherId),
      createdById: req.user.id,
    };
    if (!data.name) throw new Error('Class name is required.');

    if (req.body.action === 'update') {
      await prisma.schoolClass.update({ where: { id }, data });
    } else {
      await prisma.schoolClass.create({ data });
    }
    res.redirect('/students/classes');
  } catch (error) {
    next(error);
  }
});

router.get('/students/learners', async (req, res, next) => {
  try {
    const [students, classes] = await Promise.all([
      prisma.student.findMany({ orderBy: [{ lastName: 'asc' }, { firstName: 'asc' }] }),
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
    ]);
    const classMap = new Map(classes.map((item) => [item.id, item]));
    res.render('crud', {
      title: 'Learners',
      modelName: 'Learner',
      createAction: '/students/learners',
      columns: [
        { key: 'fullName', label: 'Learner' },
        { key: 'gender', label: 'Gender' },
        { key: 'dateOfBirth', label: 'Date of birth' },
        { key: 'displayClass', label: 'Class' },
        { key: 'admissionDate', label: 'Admission date' },
      ],
      fields: [
        { name: 'firstName', label: 'First name', type: 'text', required: true },
        { name: 'lastName', label: 'Last name', type: 'text', required: true },
        { name: 'gender', label: 'Gender', type: 'select', required: true, options: [
          { value: 'MALE', label: 'Male' }, { value: 'FEMALE', label: 'Female' },
        ] },
        { name: 'dateOfBirth', label: 'Date of birth', type: 'date', required: true },
        { name: 'schoolClassId', label: 'Class', type: 'select', options: classes.map((item) => ({ value: item.id, label: item.name })) },
        { name: 'admissionDate', label: 'Admission date', type: 'date', required: true },
      ],
      items: students.map((item) => ({
        ...item,
        fullName: `${item.firstName} ${item.lastName}`,
        displayClass: item.schoolClassId ? classMap.get(item.schoolClassId)?.name || '-' : '-',
        dateOfBirth: dateString(item.dateOfBirth),
        admissionDate: dateString(item.admissionDate),
      })),
      canManage: req.user.role === 'ADMIN' || req.user.isSuperuser,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/students/learners', requireAdmin, async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') {
      await prisma.student.delete({ where: { id } });
      return res.redirect('/students/learners');
    }
    const data = {
      firstName: toText(req.body.firstName),
      lastName: toText(req.body.lastName),
      gender: toText(req.body.gender),
      dateOfBirth: toDate(req.body.dateOfBirth),
      schoolClassId: toInt(req.body.schoolClassId),
      admissionDate: toDate(req.body.admissionDate),
      createdById: req.user.id,
    };
    if (!data.firstName || !data.lastName || !data.gender || !data.dateOfBirth || !data.admissionDate) {
      throw new Error('Learner name, gender and dates are required.');
    }
    if (req.body.action === 'update') {
      await prisma.student.update({ where: { id }, data });
    } else {
      await prisma.student.create({
        data: {
          ...data,
          province: '',
          district: '',
          sector: '',
          cell: '',
          village: '',
        },
      });
    }
    res.redirect('/students/learners');
  } catch (error) {
    next(error);
  }
});

router.get('/students/enrollments', async (req, res, next) => {
  try {
    const [items, students, classes, years] = await Promise.all([
      prisma.enrollment.findMany({ orderBy: { id: 'desc' } }),
      prisma.student.findMany({ orderBy: { lastName: 'asc' } }),
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
      prisma.academicYear.findMany({ orderBy: { name: 'desc' } }),
    ]);
    const studentMap = new Map(students.map((item) => [item.id, `${item.firstName} ${item.lastName}`]));
    const classMap = new Map(classes.map((item) => [item.id, item.name]));
    const yearMap = new Map(years.map((item) => [item.id, item.name]));
    res.render('crud', {
      title: 'Placements',
      modelName: 'Placement',
      createAction: '/students/enrollments',
      columns: [
        { key: 'studentName', label: 'Learner' },
        { key: 'className', label: 'Class' },
        { key: 'yearName', label: 'Academic year' },
        { key: 'status', label: 'Status' },
        { key: 'enrolledOn', label: 'Enrolled on' },
      ],
      fields: [
        { name: 'studentId', label: 'Learner', type: 'select', required: true, options: students.map((item) => ({ value: item.id, label: `${item.firstName} ${item.lastName}` })) },
        { name: 'schoolClassId', label: 'Class', type: 'select', required: true, options: classes.map((item) => ({ value: item.id, label: item.name })) },
        { name: 'academicYearId', label: 'Academic year', type: 'select', required: true, options: years.map((item) => ({ value: item.id, label: item.name })) },
        { name: 'status', label: 'Status', type: 'select', required: true, options: ['ACTIVE', 'PROMOTED', 'REPEATED', 'TRANSFERRED', 'COMPLETED'].map((value) => ({ value, label: value })) },
        { name: 'enrolledOn', label: 'Enrolled on', type: 'date', required: true },
        { name: 'decisionDate', label: 'Decision date', type: 'date' },
        { name: 'notes', label: 'Notes', type: 'textarea' },
      ],
      items: items.map((item) => ({
        ...item,
        studentName: studentMap.get(item.studentId) || '-',
        className: classMap.get(item.schoolClassId) || '-',
        yearName: yearMap.get(item.academicYearId) || '-',
        enrolledOn: dateString(item.enrolledOn),
        decisionDate: dateString(item.decisionDate),
      })),
      canManage: req.user.role === 'ADMIN' || req.user.isSuperuser,
    });
  } catch (error) {
    next(error);
  }
});

router.post('/students/enrollments', requireAdmin, async (req, res, next) => {
  try {
    const id = toInt(req.body.id);
    if (req.body.action === 'delete') {
      await prisma.enrollment.delete({ where: { id } });
      return res.redirect('/students/enrollments');
    }
    const data = {
      studentId: toInt(req.body.studentId),
      schoolClassId: toInt(req.body.schoolClassId),
      academicYearId: toInt(req.body.academicYearId),
      status: toText(req.body.status) || 'ACTIVE',
      enrolledOn: toDate(req.body.enrolledOn),
      decisionDate: toDate(req.body.decisionDate),
      notes: toText(req.body.notes),
      createdById: req.user.id,
    };
    if (!data.studentId || !data.schoolClassId || !data.academicYearId || !data.enrolledOn) {
      throw new Error('Learner, class, academic year and enrollment date are required.');
    }
    if (req.body.action === 'update') {
      await prisma.enrollment.update({ where: { id }, data });
    } else {
      await prisma.enrollment.create({ data });
    }
    res.redirect('/students/enrollments');
  } catch (error) {
    next(error);
  }
});

router.get('/students/promotions', requireAdmin, (req, res) => {
  res.redirect('/students/enrollments');
});

router.get('/registration', async (req, res, next) => {
  try {
    const [classes, years] = await Promise.all([
      prisma.schoolClass.findMany({ orderBy: { name: 'asc' } }),
      prisma.academicYear.findMany({ orderBy: [{ isActive: 'desc' }, { name: 'desc' }] }),
    ]);
    res.render('registration', { title: 'New Registration', classes, years });
  } catch (error) {
    next(error);
  }
});

router.post('/registration', requireAdmin, async (req, res, next) => {
  try {
    const schoolClassId = toInt(req.body.schoolClassId);
    const academicYearId = toInt(req.body.academicYearId);
    const fatherName = toText(req.body.fatherName);
    const fatherIdNumber = toText(req.body.fatherIdNumber);
    const motherName = toText(req.body.motherName);
    const motherIdNumber = toText(req.body.motherIdNumber);

    const result = await prisma.$transaction(async (tx) => {
      let fatherId = null;
      let motherId = null;
      if (fatherName && fatherIdNumber) {
        const father = await tx.parent.upsert({
          where: { idNumber: fatherIdNumber },
          update: { fullName: fatherName, phoneNumber: toText(req.body.fatherPhone), relationship: 'FATHER' },
          create: {
            fullName: fatherName,
            phoneNumber: toText(req.body.fatherPhone),
            idNumber: fatherIdNumber,
            relationship: 'FATHER',
            createdById: req.user.id,
          },
        });
        fatherId = father.id;
      }
      if (motherName && motherIdNumber) {
        const mother = await tx.parent.upsert({
          where: { idNumber: motherIdNumber },
          update: { fullName: motherName, phoneNumber: toText(req.body.motherPhone), relationship: 'MOTHER' },
          create: {
            fullName: motherName,
            phoneNumber: toText(req.body.motherPhone),
            idNumber: motherIdNumber,
            relationship: 'MOTHER',
            createdById: req.user.id,
          },
        });
        motherId = mother.id;
      }

      const student = await tx.student.create({
        data: {
          firstName: toText(req.body.firstName),
          lastName: toText(req.body.lastName),
          gender: toText(req.body.gender),
          dateOfBirth: toDate(req.body.dateOfBirth),
          province: toText(req.body.province),
          district: toText(req.body.district),
          sector: toText(req.body.sector),
          cell: toText(req.body.cell),
          village: toText(req.body.village),
          admissionDate: toDate(req.body.admissionDate) || new Date(),
          schoolClassId,
          fatherId,
          motherId,
          createdById: req.user.id,
        },
      });
      await tx.enrollment.create({
        data: {
          studentId: student.id,
          schoolClassId,
          academicYearId,
          status: 'ACTIVE',
          enrolledOn: new Date(),
          notes: '',
          createdById: req.user.id,
        },
      });
      return student;
    });
    res.redirect(`/students/learners?created=${result.id}`);
  } catch (error) {
    next(error);
  }
});

router.get('/registrations', async (req, res, next) => {
  try {
    const students = await prisma.student.findMany({
      orderBy: [{ lastName: 'asc' }, { firstName: 'asc' }],
    });
    res.render('registration-list', { title: 'Registration Records', students });
  } catch (error) {
    next(error);
  }
});

module.exports = router;
