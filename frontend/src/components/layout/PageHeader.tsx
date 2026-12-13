import type { ReactNode } from 'react';

interface Props {
  title: ReactNode;
  context?: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
}

export function PageHeader({ title, context, description, actions }: Props) {
  return <header className="workspace-header">
    <div>
      {context && <p className="technical-label mb-1">{context}</p>}
      <h1>{title}</h1>
      {description && <p className="mt-2 max-w-3xl text-sm text-slate-400">{description}</p>}
    </div>
    {actions}
  </header>;
}
