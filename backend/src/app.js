require('dotenv').config();

const path = require('node:path');
const express = require('express');
const expressLayouts = require('express-ejs-layouts');
const cookieSession = require('cookie-session');
const prisma = require('./lib/prisma');
const { loadUser } = require('./middleware/auth');
const { dateString } = require('./lib/helpers');

const app = express();

app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, '../../frontend/views'));
app.set('layout', 'layout');
app.use(expressLayouts);
app.use(express.urlencoded({ extended: false }));
app.use(express.json());
app.use(express.static(path.join(__dirname, '../../frontend/static')));
app.use(cookieSession({
  name: 'nca_session',
  keys: [process.env.SESSION_SECRET || 'development-session-secret-change-me'],
  maxAge: 24 * 60 * 60 * 1000,
  sameSite: 'lax',
  secure: process.env.NODE_ENV === 'production',
}));

app.use(loadUser);
app.use((req, res, next) => {
  res.locals.user = req.user;
  res.locals.currentPath = req.path;
  res.locals.formatDate = dateString;
  next();
});

app.use('/', require('./routes/home'));
app.use('/', require('./routes/auth'));
app.use('/', require('./routes/dashboard'));
app.use('/', require('./routes/school'));
app.use('/', require('./routes/academics'));

app.use((req, res) => {
  res.status(404).render('error', {
    title: 'Page not found',
    message: 'The requested page does not exist.',
  });
});

app.use((error, req, res, next) => {
  console.error(error);
  res.status(500).render('error', {
    title: 'Application error',
    message: process.env.NODE_ENV === 'production'
      ? 'An unexpected error occurred.'
      : error.message,
  });
});

async function disconnect() {
  await prisma.$disconnect();
}

module.exports = { app, disconnect };
