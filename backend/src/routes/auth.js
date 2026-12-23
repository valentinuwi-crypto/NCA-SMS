const express = require('express');
const prisma = require('../lib/prisma');
const { verifyDjangoPassword } = require('../lib/password');

const router = express.Router();

router.get('/login', (req, res) => {
  if (req.user) return res.redirect('/dashboard');
  res.render('login', {
    title: 'Sign In',
    error: null,
    username: '',
  });
});

router.post('/login', async (req, res, next) => {
  try {
    const username = String(req.body.username || '').trim();
    const password = String(req.body.password || '');
    const user = await prisma.user.findFirst({
      where: {
        username: {
          equals: username,
          mode: 'insensitive',
        },
      },
    });

    if (!user || !user.isActive || !verifyDjangoPassword(password, user.password)) {
      return res.status(401).render('login', {
        title: 'Sign In',
        error: 'Invalid username or password.',
        username,
      });
    }

    req.session.userId = user.id;
    await prisma.user.update({
      where: { id: user.id },
      data: { lastLogin: new Date() },
    });
    res.redirect('/dashboard');
  } catch (error) {
    next(error);
  }
});

router.get('/logout', (req, res) => {
  req.session = null;
  res.redirect('/login');
});

module.exports = router;
