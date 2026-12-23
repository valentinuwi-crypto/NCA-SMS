require('dotenv').config();
const prisma = require('../backend/src/lib/prisma');
const { makeDjangoPassword } = require('../backend/src/lib/password');

async function seed() {
  const password = makeDjangoPassword('NCA2026');
  await prisma.user.upsert({
    where: { username: 'admin@nca.rw' },
    update: {
      password,
      email: 'admin@nca.rw',
      role: 'ADMIN',
      isStaff: true,
      isSuperuser: true,
      isActive: true,
      firstName: 'NCA',
      lastName: 'Admin',
    },
    create: {
      username: 'admin@nca.rw',
      password,
      email: 'admin@nca.rw',
      role: 'ADMIN',
      isStaff: true,
      isSuperuser: true,
      isActive: true,
      firstName: 'NCA',
      lastName: 'Admin',
    },
  });
  await prisma.user.upsert({
    where: { username: 'teacher@nca.rw' },
    update: {
      password,
      email: 'teacher@nca.rw',
      role: 'TEACHER',
      isStaff: false,
      isSuperuser: false,
      isActive: true,
      firstName: 'NCA',
      lastName: 'Teacher',
    },
    create: {
      username: 'teacher@nca.rw',
      password,
      email: 'teacher@nca.rw',
      role: 'TEACHER',
      isStaff: false,
      isSuperuser: false,
      isActive: true,
      firstName: 'NCA',
      lastName: 'Teacher',
    },
  });
  console.log('Seeded admin@nca.rw and teacher@nca.rw');
}

seed()
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
