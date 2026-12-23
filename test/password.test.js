const test = require('node:test');
const assert = require('node:assert/strict');
const { makeDjangoPassword, verifyDjangoPassword } = require('../backend/src/lib/password');

test('verifies a Django PBKDF2 password hash', () => {
  const encoded = makeDjangoPassword('NCA2026', 1000);
  assert.equal(verifyDjangoPassword('NCA2026', encoded), true);
  assert.equal(verifyDjangoPassword('wrong-password', encoded), false);
});

test('rejects unsupported password encodings', () => {
  assert.equal(verifyDjangoPassword('NCA2026', 'bcrypt$$2b$invalid'), false);
});
