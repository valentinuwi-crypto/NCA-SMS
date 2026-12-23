const express = require('express');
const prisma = require('../lib/prisma');
const { requireAuth } = require('../middleware/auth');

const router = express.Router();

router.get('/dashboard', requireAuth, async (req, res, next) => {
  try {
    const [
      studentCount,
      classCount,
      markCount,
      attendanceCount,
      reportCount,
      paymentCount,
      activeYear,
      activeTerm,
    ] = await Promise.all([
      prisma.student.count(),
      prisma.schoolClass.count(),
      prisma.mark.count(),
      prisma.attendance.count(),
      prisma.report.count(),
      prisma.payment.count(),
      prisma.academicYear.findFirst({ where: { isActive: true } }),
      prisma.term.findFirst({ where: { isActive: true } }),
    ]);

    res.render('dashboard', {
      title: 'Dashboard',
      stats: {
        studentCount,
        classCount,
        markCount,
        attendanceCount,
        reportCount,
        paymentCount,
      },
      activeYear,
      activeTerm,
    });
  } catch (error) {
    next(error);
  }
});

module.exports = router;
