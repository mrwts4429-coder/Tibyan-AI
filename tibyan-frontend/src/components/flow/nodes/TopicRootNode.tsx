import React from 'react';
import { Handle } from '@xyflow/react';
import { BookOpen, Sparkles } from 'lucide-react';
import { KnowledgeNodeData } from '../../../types';
import { getNodeHandlePositions } from '../layout';

export const TopicRootNode: React.FC<{ data: KnowledgeNodeData }> = ({ data }) => {
  const handles = getNodeHandlePositions(data.layoutDirection);

  return (
    <div 
      onClick={() => data.onSelectNode?.(data)}
      className="cursor-pointer bg-tibyan-emerald border-2 border-tibyan-gold shadow-xl shadow-tibyan-navy/15 rounded-2xl p-4 w-[260px] transition-all hover:scale-105 hover:shadow-tibyan-emerald/20"
    >
      <Handle type="target" position={handles.target} className="!bg-tibyan-gold w-3 h-3" />

      <div className="flex items-center justify-between mb-2">
        <span className="flex items-center gap-1.5 text-xs font-bold text-tibyan-goldLight bg-white/10 px-2 py-0.5 rounded-full border border-white/20">
          <BookOpen className="w-3.5 h-3.5" />
          {data.category || 'مبحث فقهي'}
        </span>
        <Sparkles className="w-4 h-4 text-tibyan-gold animate-pulse" />
      </div>

      <h3 className="font-bold text-base text-white font-cairo line-clamp-2 leading-snug">
        {data.label}
      </h3>

      {data.source_status === 'VERIFIED_CORPUS' && data.book_name && (
        <div className="mt-2 text-[11px] text-emerald-50/80 border-t border-white/20 pt-1.5 flex items-center justify-between">
          <span className="truncate max-w-[170px]">{data.book_name}</span>
          {data.page_number && <span className="text-tibyan-goldLight font-mono">ص {data.page_number}</span>}
        </div>
      )}

      <Handle type="source" position={handles.source} className="!bg-tibyan-gold w-3 h-3" />
    </div>
  );
};
