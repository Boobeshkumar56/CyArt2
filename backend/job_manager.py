import threading
import uuid
import time

# Job states: pending, running, done, error
class JobManager:
    def __init__(self):
        self.jobs = {}
        self.lock = threading.Lock()

    def start_job(self, func, *args, **kwargs):
        job_id = str(uuid.uuid4())
        job = {
            'id': job_id,
            'status': 'pending',
            'result': None,
            'error': None,
            'start_time': time.time(),
            'end_time': None
        }
        with self.lock:
            self.jobs[job_id] = job
        thread = threading.Thread(target=self._run_job, args=(job_id, func, args, kwargs), daemon=True)
        thread.start()
        return job_id

    def _run_job(self, job_id, func, args, kwargs):
        with self.lock:
            self.jobs[job_id]['status'] = 'running'
        try:
            result = func(*args, **kwargs)
            with self.lock:
                self.jobs[job_id]['status'] = 'done'
                self.jobs[job_id]['result'] = result
                self.jobs[job_id]['end_time'] = time.time()
        except Exception as e:
            with self.lock:
                self.jobs[job_id]['status'] = 'error'
                self.jobs[job_id]['error'] = str(e)
                self.jobs[job_id]['end_time'] = time.time()

    def get_job(self, job_id):
        with self.lock:
            return self.jobs.get(job_id)

    def get_status(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return None
            return {
                'id': job_id,
                'status': job['status'],
                'result': job['result'],
                'error': job['error'],
                'start_time': job['start_time'],
                'end_time': job['end_time']
            }

job_manager = JobManager()
