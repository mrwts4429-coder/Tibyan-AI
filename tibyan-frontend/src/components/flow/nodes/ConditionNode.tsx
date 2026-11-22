import React from 'react';
import { Handle, Position } from '@xyflow/react';
import { CheckCircle2, ShieldAlert } from 'lucide-react';
import { KnowledgeNodeData } from '../../../types/tree';

export const ConditionNode: React.FC<{ data: KnowledgeNodeData }> = ({ data }) => {
  return (
    <div 
      onClick={() => data.onSelectNode?.(data)}
      className="cursor-pointer bg-tibyan-navyCard border border-tibyan-emerald/40 hover:border-tibyan-emerald shadow-lg shadow-black/20 rounded-xl p-3.5 w-[260px] transition-all hover:scale-102 hover:shadow-tibyan-emerald/15"
    >
      <Handle type="target" position={Position.Right} className="!bg-tibyan-emerald w-2.5 h-2.5" />

      <div className="flex items-center justify-between mb-1.5">
        <span className="flex items-center gap-1 text-[11px] font-bold text-tibyan-emerald bg-tibyan-emerald/10 px-2 py-0.5 rounded-full border border-tibyan-emerald/25">
          <CheckCircle2 className="w-3 h-3" />
          {data.category || 'شرط'}
        </span>
        {data.source_status === 'VERIFIED_CORPUS' && (
          <span className="text-[10px] text-tibyan-emerald font-semibold bg-emerald-950/60 px-1.5 py-0.5 rounded">موثق</span>
        )}
      </div>

      <p className="font-semibold text-sm text-slate-100 font-cairo leading-relaxed">
        {data.label}
      </p>

      {data.book_name && (
        <div className="mt-2 text-[10px] text-slate-400 border-t border-slate-800/80 pt-1 flex items-center justify-between">
          <span className="truncate max-w-[170px]">{data.book_name}</span>
          {data.page_number && <span className="text-tibyan-emerald font-mono">ص {data.page_number}</span>}
        </div>
      )}

      <Handle type="source" position={Position.Left} className="!bg-tibyan-emerald w-2.5 h-2.5" />
    </div>
  );
};
