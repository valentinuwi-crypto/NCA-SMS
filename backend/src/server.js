const { app, disconnect } = require('./app');

const port = Number(process.env.PORT) || 8000;
const server = app.listen(port, () => {
  console.log(`NCA School Management running at http://localhost:${port}`);
});

async function shutdown(signal) {
  console.log(`${signal} received. Closing server.`);
  server.close(async () => {
    await disconnect();
    process.exit(0);
  });
}

process.on('SIGTERM', () => shutdown('SIGTERM'));
process.on('SIGINT', () => shutdown('SIGINT'));
