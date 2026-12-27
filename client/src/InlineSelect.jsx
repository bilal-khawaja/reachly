import { memo, useState } from 'react';
import { ChevronDown } from 'lucide-react';
import { SelectCombo } from './ComboField.jsx';

// A table cell that looks like a select; the combobox mounts only once clicked, which keeps long tables fast.
export default memo(function InlineSelect({ id, value, options, onChange, label }) {
  const [active, setActive] = useState(false);
  if (active) {
    return (
      <SelectCombo options={options} value={value} placeholder={label} className="[&_input]:text-center"
        defaultOpen onOpenChange={(o) => { if (!o) setActive(false); }} onChange={(v) => { setActive(false); onChange(id, v); }} />
    );
  }
  return (
    <button type="button" onClick={() => setActive(true)} aria-label={`Change ${label.toLowerCase()}`}
      className="flex h-8 w-full cursor-pointer items-center justify-center gap-2 rounded-lg border border-input bg-transparent px-2.5 text-sm capitalize transition-colors hover:border-ring dark:bg-input/30">
      <span className="flex-1 text-center">{options.find((o) => o.value === value)?.label ?? value}</span>
      <ChevronDown className="size-4 text-muted-foreground" aria-hidden />
    </button>
  );
});
