const crypto = require('node:crypto');

function verifyDjangoPassword(password, encoded) {
  const [algorithm, iterationsText, salt, expected] = encoded.split('$');
  if (algorithm !== 'pbkdf2_sha256') return false;

  const iterations = Number(iterationsText);
  if (!Number.isInteger(iterations) || iterations <= 0) return false;

  const actual = crypto
    .pbkdf2Sync(password, salt, iterations, 32, 'sha256')
    .toString('base64');

  const actualBuffer = Buffer.from(actual);
  const expectedBuffer = Buffer.from(expected);
  if (actualBuffer.length !== expectedBuffer.length) return false;
  return crypto.timingSafeEqual(actualBuffer, expectedBuffer);
}

function makeDjangoPassword(password, iterations = 600000) {
  const salt = crypto.randomBytes(12).toString('base64').replaceAll('/', '_');
  const hash = crypto
    .pbkdf2Sync(password, salt, iterations, 32, 'sha256')
    .toString('base64');
  return `pbkdf2_sha256$${iterations}$${salt}$${hash}`;
}

module.exports = { verifyDjangoPassword, makeDjangoPassword };
