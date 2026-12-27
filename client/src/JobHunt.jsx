import { useCallback, useEffect, useState } from 'react';
import { Pencil, Trash2 } from 'lucide-react';
import { api, JOB_STATUS_OPTIONS, LOCATION_OPTIONS } from './api.js';
import InlineSelect from './InlineSelect.jsx';
import FadeScroll from './FadeScroll.jsx';
import JobForm from './JobForm.jsx';
import ImportDialog from './ImportDialog.jsx';
import ConfirmDialog from './ConfirmDialog.jsx';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { cn } from '@/lib/utils';

const HEADS = ['Company', 'Role', 'Location wording', 'Years asked', 'Pay', 'Source', 'Link', 'Contact in post', 'Status', 'Founder / CTO', 'Founder email', 'Notes'];
const href = (u) => (/^https?:\/\//i.test(u) ? u : `https://${u}`);
const dash = (v) => v || <span className="text-muted-foreground">—</span>;

// `editing` lives in the parent so the navbar's "Add job" button can open the form.
export default function JobHunt({ editing, setEditing, notify, inputClass, scrollRef }) {
  const [jobs, setJobs] = useState([]);
  const [tab, setTab] = useState('all');
  const [q, setQ] = useState('');
  const [confirming, setConfirming] = useState(null);
  const [importing, setImporting] = useState(false);
  const [selectMode, setSelectMode] = useState(false);
  const [selected, setSelected] = useState(() => new Set());
  const exitSelect = () => { setSelectMode(false); setSelected(new Set()); };
  const toggle = (id, on) => setSelected((s) => { const n = new Set(s); on ? n.add(id) : n.delete(id); return n; });
  const fail = useCallback((e) => notify('error', 'Something went wrong', e.message), [notify]);
  const load = useCallback(() => api.jobs().then(setJobs).catch(fail), [fail]);
  useEffect(() => { load(); }, [load]);

  const patch = useCallback((id, body) => api.updateJob(id, body).then(load).catch(fail), [load, fail]);
  const setStatus = useCallback((id, v) => patch(id, { status: v }), [patch]);
  const setLocation = useCallback((id, v) => patch(id, { location: v }), [patch]);

  const needle = q.trim().toLowerCase();
  const visible = jobs.filter((j) => (tab === 'all' || j.status === tab) && (!needle || `${j.company} ${j.role}`.toLowerCase().includes(needle)));

  const picked = visible.filter((j) => selected.has(j.id));

  function editPicked() {
    if (picked.length > 1) return notify('warning', 'Only one row can be edited at a time', `You have ${picked.length} rows selected. Select a single row to edit it.`);
    setEditing(picked[0]);
  }
  const deletePicked = () => setConfirming({
    title: `Delete ${picked.length} job${picked.length > 1 ? 's' : ''}?`,
    description: 'If you confirm, they will be permanently deleted.',
    run: () => Promise.all(picked.map((j) => api.removeJob(j.id)))
      .then(() => { setSelected(new Set()); notify('deleted', picked.length > 1 ? `${picked.length} jobs deleted` : 'Job deleted'); })
      .catch(fail).finally(load),
  });

  return (
    <>
      <Tabs value={tab} onValueChange={(v) => { setTab(v); setSelected(new Set()); }}>
        <div className="flex justify-center overflow-x-auto pb-1">
          <TabsList>
            <TabsTrigger value="all" className="px-3">All</TabsTrigger>
            {JOB_STATUS_OPTIONS.map((s) => <TabsTrigger key={s.value} value={s.value} className="px-3 capitalize">{s.label}</TabsTrigger>)}
          </TabsList>
        </div>
      </Tabs>

      <div className="flex min-h-9 flex-wrap items-center justify-center gap-2">
        <input className={cn(inputClass, 'w-64')} placeholder="Search company / role" value={q} onChange={(e) => setQ(e.target.value)} />
        <Button variant={selectMode ? 'secondary' : 'outline'} className="glass-field h-9" aria-pressed={selectMode} onClick={() => (selectMode ? exitSelect() : setSelectMode(true))}>
          {selectMode ? 'Cancel' : 'Select'}
        </Button>
        <Button variant="outline" className="glass-field h-9" onClick={() => setImporting(true)}>Import</Button>
        <Button variant="outline" className="glass-field h-9" onClick={() => api.exportJobs().catch(fail)}>Export</Button>
        {selectMode && picked.length > 0 && (
          <div className="flex items-center gap-1 pl-1">
            <span className="text-sm text-muted-foreground">{picked.length} selected</span>
            <Button variant="ghost" size="icon" aria-label="Edit selected" title="Edit selected" onClick={editPicked}><Pencil className="size-4" /></Button>
            <Button variant="ghost" size="icon" aria-label="Delete selected" title="Delete selected" className="text-destructive hover:bg-destructive/10 hover:text-destructive" onClick={deletePicked}><Trash2 className="size-5" /></Button>
          </div>
        )}
      </div>

      <div className="rounded-lg border bg-card">
        <FadeScroll onElement={scrollRef}>
          <Table className="min-w-max [&_td]:px-6 [&_th]:px-6">
            <TableHeader className="[&_th]:sticky [&_th]:top-0 [&_th]:z-10 [&_th]:bg-card [&_th]:shadow-[inset_0_-1px_0_var(--border)]">
              <TableRow>{selectMode && <TableHead className="w-10" />}{HEADS.map((h) => <TableHead key={h} className="text-center">{h}</TableHead>)}</TableRow>
            </TableHeader>
            <TableBody>
              {visible.map((j) => (
                <TableRow key={j.id} data-state={selected.has(j.id) ? 'selected' : undefined}>
                  {selectMode && <TableCell><Checkbox aria-label={`Select ${j.company}`} checked={selected.has(j.id)} onCheckedChange={(on) => toggle(j.id, on)} /></TableCell>}
                  <TableCell className="font-medium">{j.company}</TableCell>
                  <TableCell className="min-w-56 max-w-72 whitespace-normal">{j.role}</TableCell>
                  <TableCell><div className="w-32"><InlineSelect id={j.id} label="Location" value={j.location} options={LOCATION_OPTIONS} onChange={setLocation} /></div></TableCell>
                  <TableCell className="text-center">{dash(j.years_asked)}</TableCell>
                  <TableCell className="text-center">{dash(j.pay)}</TableCell>
                  <TableCell className="text-center">{dash(j.source)}</TableCell>
                  <TableCell className="text-center">{j.link ? <a href={href(j.link)} title={j.link} target="_blank" rel="noreferrer" className="text-primary underline-offset-4 hover:underline">Open</a> : dash()}</TableCell>
                  <TableCell className="text-center">{dash(j.contact)}</TableCell>
                  <TableCell><div className="w-40"><InlineSelect id={j.id} label="Status" value={j.status} options={JOB_STATUS_OPTIONS} onChange={setStatus} /></div></TableCell>
                  <TableCell className="text-center">{dash(j.founder)}</TableCell>
                  <TableCell className="text-center">{dash(j.founder_email)}</TableCell>
                  <TableCell className="min-w-56 max-w-72 whitespace-normal"><span className="break-words text-sm text-muted-foreground">{dash(j.notes)}</span></TableCell>
                </TableRow>
              ))}
              {!visible.length && <TableRow><TableCell colSpan={HEADS.length + (selectMode ? 1 : 0)} className="py-10 text-center text-muted-foreground">No jobs here yet.</TableCell></TableRow>}
            </TableBody>
          </Table>
        </FadeScroll>
      </div>

      {confirming && <ConfirmDialog title={confirming.title} description={confirming.description} onCancel={() => setConfirming(null)} onConfirm={() => { const run = confirming.run; setConfirming(null); run(); }} />}
      {importing && (
        <ImportDialog
          source={api.jobImport}
          onClose={() => setImporting(false)}
          onImported={(r) => {
            setImporting(false); load();
            const skipped = [r.skipped_duplicates && `${r.skipped_duplicates} duplicates`, r.skipped_invalid && `${r.skipped_invalid} invalid`].filter(Boolean).join(', ');
            notify('success', `${r.imported} job${r.imported === 1 ? '' : 's'} imported`, skipped ? `Skipped ${skipped}.` : undefined);
          }}
        />
      )}
      {editing && <JobForm initial={editing} onClose={() => setEditing(null)} onSaved={() => { const edited = !!editing.id; setEditing(null); load(); notify('success', edited ? 'Job updated' : 'Job added'); }} />}
    </>
  );
}
