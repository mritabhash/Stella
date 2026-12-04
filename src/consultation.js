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
 const previous = branch.findLast(m => m.role === 'assistant');
 return {
  profile: {id, name, date, time, place},
  ...(previous?.consultation ? {consultation: previous.consultation} : {})
 };
}

export function readConsultation(header) {
 if (!header) return undefined;
 const binary = atob(header.replace(/-/g, '+').replace(/_/g, '/'));
 const decoded = JSON.parse(new TextDecoder().decode(Uint8Array.from(binary, ch => ch.charCodeAt(0))));
 if (!decoded || typeof decoded !== 'object' || Array.isArray(decoded)) throw Error('Could not read consultation context. Please retry.');
 return decoded;
}
