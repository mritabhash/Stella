import {defineConfig} from 'vite';
import {resolve} from 'node:path';
import {readFileSync} from 'node:fs';
import thirdPartyNotices from './scripts/third-party-notices.mjs';
// This credential stays in the local proxy; never expose it through VITE_* or public/.
const panjikaProxy={target:'http://127.0.0.1:8001',configure(proxy){proxy.on('proxyReq',(proxyReq,req)=>{proxyReq.removeHeader('x-stella-token');if(['/api/characters/stella/panjika/day','/api/characters/stella/charts/natal'].includes(req.url?.split('?')[0])){try{proxyReq.setHeader('x-stella-token',readFileSync(resolve(process.env.STELLA_PROXY_TOKEN_FILE || '.runtime/stella-api-token'),'utf8').trim())}catch{/* Backend returns a clear unavailable/auth error. */}}})}};
const chatProxy={target:'http://127.0.0.1:8100',configure(proxy){proxy.on('proxyReq',req=>{req.removeHeader('x-stella-token');req.setHeader('x-stella-token',readFileSync(resolve(process.env.STELLA_PROXY_TOKEN_FILE || '.runtime/stella-api-token'),'utf8').trim())})}};
const proxy={'^/api/account(?:[/?]|$)':chatProxy,'^/api/characters/stella/(chat|transcribe|places)(?:\\?|$)':chatProxy,'/api/characters/':panjikaProxy};
// `vite build --mode release` leaves out the palm reader and its model weights until their rights are cleared (LICENSE_REGISTER.md, D2).
export default defineConfig(({mode})=>({plugins:[thirdPartyNotices()],define:{__PALM_READER__:JSON.stringify(mode!=='release')},server:{watch:{ignored:['**/.ai-venv/**','**/models/**','**/.taste-skill/**','**/output/**','**/.venv/**','**/.runtime/**','**/backend/**']},proxy},preview:{proxy},build:{rollupOptions:{input:{stella:resolve('index.html'),rhea:resolve('rhea.html')}}}}));
