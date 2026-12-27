import { useState } from 'react';
import { api, JOB_STATUS_OPTIONS, LOCATION_OPTIONS } from './api.js';
import { fieldClass, labelClass } from './fields.js';
import { SelectCombo } from './ComboField.jsx';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardFooter } from '@/components/ui/card';

const EMPTY = { company: '', role: '', location: 'global', years_asked: '', pay: '', source: '', link: '', contact: '', status: 'not_applied', founder: '', founder_email: '', notes: '' };

export default function JobForm({ initial, onClose, onSaved }) {
  const [f, setF] = useState({ ...EMPTY, ...Object.fromEntries(Object.entries(initial).filter(([, v]) => v != null)) });
  const [err, setErr] = useState('');
  const put = (k, v) => setF((s) => ({ ...s, [k]: v }));
  const text = (k, label, props) => (
    <label className={labelClass}>{label}<input className={fieldClass} value={f[k]} onChange={(e) => put(k, e.target.value)} {...props} /></label>
  );

  async function submit(e) {
    e.preventDefault();
    const body = Object.fromEntries(Object.keys(EMPTY).map((k) => [k, f[k]]));
    try {
      initial.id ? await api.updateJob(initial.id, body) : await api.createJob(body);
      onSaved();
    } catch (x) { setErr(x.message); }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-black/50 p-4" onClick={onClose}>
      <Card className="w-full max-w-xl" onClick={(e) => e.stopPropagation()}>
        <form onSubmit={submit} className="grid gap-4">
          <CardHeader>
            <CardTitle>{initial.id ? 'Edit job' : 'Add job'}</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-3">
            {err && <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-sm text-destructive">{err}</div>}
            <div className="grid gap-3 sm:grid-cols-2">
              {text('company', 'Company *', { required: true, autoFocus: true })}
              {text('role', 'Role *', { required: true })}
            </div>
            {text('link', 'Link', { placeholder: 'None' })}
            <div className="grid gap-3 sm:grid-cols-3">
              {text('years_asked', 'Years asked')}
              {text('pay', 'Pay')}
              {text('source', 'Source')}
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className={labelClass}>Location wording
                <SelectCombo options={LOCATION_OPTIONS} value={f.location} onChange={(v) => put('location', v)} placeholder="Location" />
              </div>
              <div className={labelClass}>Status
                <SelectCombo options={JOB_STATUS_OPTIONS} value={f.status} onChange={(v) => put('status', v)} placeholder="Status" />
              </div>
            </div>
            {text('contact', 'Contact in post')}
            <div className="grid gap-3 sm:grid-cols-2">
              {text('founder', 'Founder / CTO')}
              {text('founder_email', 'Founder email', { type: 'email' })}
            </div>
            <label className={labelClass}>Notes
              <textarea className={fieldClass + ' h-auto py-2'} rows="3" value={f.notes} onChange={(e) => put('notes', e.target.value)} />
            </label>
          </CardContent>
          <CardFooter className="justify-end gap-2">
            <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
            <Button type="submit">Save</Button>
          </CardFooter>
        </form>
      </Card>
    </div>
  );
}
