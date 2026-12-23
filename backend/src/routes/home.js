const express = require('express');
const prisma = require('../lib/prisma');

const router = express.Router();

router.get('/', async (req, res, next) => {
  try {
    const schoolProfile = await prisma.schoolProfile.findFirst({
      orderBy: { id: 'asc' },
    });
    const announcements = await prisma.announcement.findMany({
      where: { isActive: true },
      orderBy: [{ order: 'asc' }, { createdAt: 'desc' }],
      take: 5,
    });
    res.render('home', {
      title: 'NCA School Management',
      schoolProfile,
      announcements,
    });
  } catch (error) {
    next(error);
  }
});

router.get('/health', (req, res) => {
  res.json({ status: 'ok', database: 'neon-postgresql' });
});

module.exports = router;
