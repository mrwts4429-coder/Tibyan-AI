import React from 'react';
import { Handle, Position } from '@xyflow/react';
import { BookOpen, Sparkles } from 'lucide-react';
import { KnowledgeNodeData } from '../../../types/tree';

export const TopicRootNode: React.FC<{ data: KnowledgeNodeData }> = ({ data }) => {
  return (
    <div 
      onClick={() => data.onSelectNode?.(data)}
      className="cursor-pointer bg-gradient-to-br from-tibyan-navyCard to-tibyan-dark border-2 border-tibyan-gold shadow-xl shadow-tibyan-gold/10 rounded-xl p-4 w-[260px] transition-all hover:scale-105 hover:shadow-tibyan-gold/25"
    >
      {/* Target handle on Right (RTL in-flow) */}
      <Handle type="target" position={Position.Right} className="!bg-tibyan-gold w-3 h-3" />

      <div className="flex items-center justify-between mb-2">
        <span className="flex items-center gap-1.5 text-xs font-bold text-tibyan-gold bg-tibyan-gold/10 px-2 py-0.5 rounded-full border border-tibyan-gold/30">
          <BookOpen className="w-3.5 h-3.5" />
          {data.category || 'مبحث فقهي'}
        </span>
        <Sparkles className="w-4 h-4 text-tibyan-gold animate-pulse" />
      </div>

      <h3 className="font-bold text-base text-white font-cairo line-clamp-2 leading-snug">
        {data.label}
      </h3>

      {data.source_status === 'VERIFIED_CORPUS' && data.book_name && (
        <div className="mt-2 text-[11px] text-slate-400 border-t border-tibyan-navyBorder pt-1.5 flex items-center justify-between">
          <span className="truncate max-w-[170px]">{data.book_name}</span>
          {data.page_number && <span className="text-tibyan-goldLight font-mono">ص {data.page_number}</span>}
        </div>
      )}

      {/* Source handle on Left (RTL out-flow) */}
      <Handle type="source" position={Position.Left} className="!bg-tibyan-gold w-3 h-3" />
    </div>
  );
};
