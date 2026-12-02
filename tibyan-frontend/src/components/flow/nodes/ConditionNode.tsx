import React from 'react';
import { Handle } from '@xyflow/react';
import { CheckCircle2, ShieldAlert } from 'lucide-react';
import { KnowledgeNodeData } from '../../../types';
import { getNodeHandlePositions } from '../layout';

export const ConditionNode: React.FC<{ data: KnowledgeNodeData }> = ({ data }) => {
  const handles = getNodeHandlePositions(data.layoutDirection);

  return (
    <div 
      onClick={() => data.onSelectNode?.(data)}
      className="cursor-pointer bg-white border border-emerald-800/20 hover:border-tibyan-emerald shadow-lg shadow-tibyan-navy/10 rounded-xl p-3.5 w-[260px] transition-all hover:scale-102 hover:shadow-emerald-900/10"
    >
      <Handle type="target" position={handles.target} className="!bg-tibyan-emerald w-2.5 h-2.5" />

      <div className="flex items-center justify-between mb-1.5">
        <span className="flex items-center gap-1 text-[11px] font-bold text-tibyan-emerald bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-100">
          <CheckCircle2 className="w-3 h-3" />
          {data.category || 'شرط'}
        </span>
        {data.source_status === 'VERIFIED_CORPUS' && (
          <span className="text-[10px] text-tibyan-emerald font-semibold bg-emerald-50 px-1.5 py-0.5 rounded">موثق</span>
        )}
      </div>

      <p className="font-semibold text-sm text-tibyan-navy font-cairo leading-relaxed">
        {data.label}
      </p>

      {data.source_status === 'VERIFIED_CORPUS' && data.book_name && (
        <div className="mt-2 text-[10px] text-slate-500 border-t border-tibyan-navyBorder pt-1 flex items-center justify-between">
          <span className="truncate max-w-[170px]">{data.book_name}</span>
          {data.page_number && <span className="text-tibyan-emerald font-mono">ص {data.page_number}</span>}
        </div>
      )}

      <Handle type="source" position={handles.source} className="!bg-tibyan-emerald w-2.5 h-2.5" />
    </div>
  );
};
