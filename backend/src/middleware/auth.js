const prisma = require('../lib/prisma');

async function loadUser(req, res, next) {
  if (!req.session?.userId) {
    req.user = null;
    return next();
  }

  try {
    req.user = await prisma.user.findUnique({
      where: { id: req.session.userId },
    });
    next();
  } catch (error) {
    next(error);
  }
}

function requireAuth(req, res, next) {
  if (!req.user) {
    return res.redirect('/login');
  }
  next();
}

function requireAdmin(req, res, next) {
  if (!req.user || (req.user.role !== 'ADMIN' && !req.user.isSuperuser)) {
    return res.status(403).render('error', {
      title: 'Access denied',
      message: 'This area is available to administrators only.',
    });
  }
  next();
}

module.exports = { loadUser, requireAuth, requireAdmin };
