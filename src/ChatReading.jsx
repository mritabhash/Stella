import React from 'react';
import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

export default function ChatReading({message}){
 const text=message.content;
 const lines=text.split('\n');
 const factors=lines.filter(line=>line.startsWith('- '));
 const isChart=message.activity==='astrology.chart.ready';
 const isDay=message.activity==='panjika.result.ready';
 const prose=value=><Markdown remarkPlugins={[remarkGfm]}>{value}</Markdown>;
 if(!(isChart||isDay)||!factors.length)return prose(text);
 const first=lines.indexOf(factors[0]),last=lines.indexOf(factors.at(-1));
 return <section className="folio-reading">{prose(lines.slice(0,first).join('\n'))}<details open><summary>{isChart?'Planetary placements':'Daily Panjika elements'}</summary><dl>{factors.map(line=>{const [name,...parts]=line.slice(2).split(' · ');return <React.Fragment key={name}><dt>{name}</dt><dd>{parts.join(' · ')}</dd></React.Fragment>})}</dl></details>{prose(lines.slice(last+1).join('\n'))}</section>;
}
