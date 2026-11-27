import React from 'react';
import { Handle, Position } from '@xyflow/react';
import { Columns3 } from 'lucide-react';
import { KnowledgeNodeData } from '../../../types/tree';

export const PillarNode: React.FC<{ data: KnowledgeNodeData }> = ({ data }) => {
  return (
    <div 
      onClick={() => data.onSelectNode?.(data)}
      className="cursor-pointer bg-tibyan-navyCard border-2 border-emerald-500/70 shadow-lg shadow-emerald-500/10 rounded-xl p-3.5 w-[260px] transition-all hover:scale-102 hover:border-emerald-400"
    >
      <Handle type="target" position={Position.Right} className="!bg-emerald-400 w-2.5 h-2.5" />

      <div className="flex items-center justify-between mb-1.5">
        <span className="flex items-center gap-1 text-[11px] font-bold text-emerald-300 bg-emerald-950/80 px-2 py-0.5 rounded-full border border-emerald-500/30">
          <Columns3 className="w-3 h-3" />
          {data.category || 'ركن أساسي'}
        </span>
      </div>

      <p className="font-bold text-sm text-white font-cairo leading-relaxed">
        {data.label}
      </p>

      {data.source_status === 'VERIFIED_CORPUS' && data.book_name && (
        <div className="mt-2 text-[10px] text-slate-400 border-t border-slate-800/80 pt-1 flex items-center justify-between">
          <span className="truncate max-w-[170px]">{data.book_name}</span>
          {data.page_number && <span className="text-emerald-400 font-mono">ص {data.page_number}</span>}
        </div>
      )}

      <Handle type="source" position={Position.Left} className="!bg-emerald-400 w-2.5 h-2.5" />
    </div>
  );
};
