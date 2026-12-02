import React from 'react';
import { Handle } from '@xyflow/react';
import { AlertOctagon } from 'lucide-react';
import { KnowledgeNodeData } from '../../../types';
import { getNodeHandlePositions } from '../layout';

export const ProhibitionNode: React.FC<{ data: KnowledgeNodeData }> = ({ data }) => {
  const handles = getNodeHandlePositions(data.layoutDirection);

  return (
    <div 
      onClick={() => data.onSelectNode?.(data)}
      className="cursor-pointer bg-[#FFF9F8] border border-tibyan-ruby/30 hover:border-tibyan-ruby shadow-lg shadow-tibyan-navy/10 rounded-xl p-3.5 w-[260px] transition-all hover:scale-102 hover:shadow-tibyan-ruby/10"
    >
      <Handle type="target" position={handles.target} className="!bg-tibyan-ruby w-2.5 h-2.5" />

      <div className="flex items-center justify-between mb-1.5">
        <span className="flex items-center gap-1 text-[11px] font-bold text-tibyan-ruby bg-tibyan-ruby/10 px-2 py-0.5 rounded-full border border-tibyan-ruby/25">
          <AlertOctagon className="w-3 h-3" />
          {data.category || 'مبطل ومانع'}
        </span>
      </div>

      <p className="font-semibold text-sm text-tibyan-navy font-cairo leading-relaxed">
        {data.label}
      </p>

      {data.source_status === 'VERIFIED_CORPUS' && data.book_name && (
        <div className="mt-2 text-[10px] text-slate-500 border-t border-tibyan-navyBorder pt-1 flex items-center justify-between">
          <span className="truncate max-w-[170px]">{data.book_name}</span>
          {data.page_number && <span className="text-tibyan-ruby font-mono">ص {data.page_number}</span>}
        </div>
      )}

      <Handle type="source" position={handles.source} className="!bg-tibyan-ruby w-2.5 h-2.5" />
    </div>
  );
};
