// k6 load test for the Cloud Storytelling System
// Each virtual user repeatedly: creates a story (POST /stories), then reads it back (GET /stories/{id}).
//
// Run examples (app tunnel must be running on port 18080):
//   k6 run -e VUS=1  -e DURATION=30s tests/load-test.js
//   k6 run -e VUS=5  -e DURATION=30s tests/load-test.js
//   k6 run -e VUS=10 -e DURATION=30s tests/load-test.js

import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:18080';

export const options = {
  vus: Number(__ENV.VUS || 1),
  duration: __ENV.DURATION || '30s',
};

export default function () {
  const payload = JSON.stringify({
    title: `Load test VU${__VU} iteration ${__ITER}`,
    story_direction: 'A hero discovers that their closest friend has betrayed them.',
  });
  const headers = { headers: { 'Content-Type': 'application/json' } };

  // 1. Create a story (runs all four agents and saves versions in PostgreSQL)
  const created = http.post(`${BASE_URL}/stories`, payload, headers);
  const createdOk = check(created, {
    'POST /stories status is 200': (r) => r.status === 200,
    'story completed': (r) => r.status === 200 && r.json('status') === 'completed',
  });

  // 2. Read the story back (what a "new user" would see)
  if (createdOk) {
    const storyId = created.json('story_id');
    const fetched = http.get(`${BASE_URL}/stories/${storyId}`);
    check(fetched, {
      'GET /stories/{id} status is 200': (r) => r.status === 200,
    });
  }

  sleep(1);
}