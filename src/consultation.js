// A fresh scope starts whenever the user grants or revokes access to a profile.
// Only the contiguous branch in that scope may supply history or consultation state.
export function scopedBranch(turns, scope = '') {
 let start = turns.length;
 while (start > 0 && (turns[start - 1].scope || '') === scope) start--;
 return turns.slice(start);
}

export function consultationInput(profile, authorizedId, branch) {
 if (!profile || profile.id !== authorizedId) return {};
 const {id, name, date, time, place} = profile;
 const previous = branch.findLast(m => m.role === 'assistant' && !m.incomplete);
 const question = branch.at(-1)?.content || '';
 const resume = /(?:resume|return to|back to|continue|আবার|ফিরে|abar).{0,40}(?:dasha|dasa|dosha|দশা)/i.test(question);
 const context = resume ? branch.findLast(m => m.role === 'assistant' && !m.incomplete && m.consultation) : previous;
 return {
  profile: {id, name, date, time:time||null, place,
   ...(profile.relationship?{relationship:profile.relationship}:{}),
   ...(profile.place_id?{place_id:Number(profile.place_id)}:{}),
   ...(profile.time_precision?{time_precision:profile.time_precision}:{}),
   ...(profile.time_end?{time_end:profile.time_end}:{}),
   ...(profile.fold==='0'||profile.fold==='1'||profile.fold===0||profile.fold===1?{fold:Number(profile.fold)}:{})},
  ...(context?.consultation ? {consultation: context.consultation} : {})
 };
}

export function readConsultation(header) {
 if (!header) return undefined;
 const binary = atob(header.replace(/-/g, '+').replace(/_/g, '/'));
 const decoded = JSON.parse(new TextDecoder().decode(Uint8Array.from(binary, ch => ch.charCodeAt(0))));
 if (!decoded || typeof decoded !== 'object' || Array.isArray(decoded)) throw Error('Could not read consultation context. Please retry.');
 return decoded;
}

// Keep recent turns intact and reserve one earlier exchange for an explicit recall.
export function consultationHistory(branch) {
 const completed=branch.filter(m=>!m.incomplete && m.content.trim());
 const recent=completed.slice(-8);
 const query=completed.at(-1)?.content.toLowerCase() || '';
 if(completed.length>8 && /earlier|previous|remember|mentioned|back to|আগে|আবার|abar/i.test(query)){
  const words=query.match(/[\p{L}\p{M}]{3,}/gu) || [];
  const older=completed.slice(0,-6);
  let best=-1, highest=0;
  for(let i=0;i<older.length;i++){
   if(older[i].role!=='user')continue;
   const candidate=older[i].content.toLowerCase();
   const score=words.filter(w=>!['the','what','earlier','remember','about','mentioned','previous'].includes(w) && candidate.includes(w)).length;
   if(score && score>=highest){best=i;highest=score}
  }
  if(best>=0){
   const exchange=older.slice(best,best+2).filter((m,i)=>i===0 || m.role==='assistant');
   recent.splice(0,recent.length,...exchange,...completed.slice(-6));
  }
 }
 return recent.map(({role,content})=>({role,content:role==='assistant'?content.slice(0,2400):content}));
}
