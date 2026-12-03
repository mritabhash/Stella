import model from '../ai/third_party/palm-line-reader/models/student_fp16.onnx?url';
import wasm from '../node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.wasm?url';
import {PalmLineSegmenter} from '../ai/third_party/palm-line-reader/web/palmLines.js';
let session;
export async function segmentPalm(url){
 const ort=await import('onnxruntime-web/wasm');ort.env.wasm.numThreads=1;ort.env.wasm.wasmPaths={wasm:new URL(wasm,location.href).href};
 session??=PalmLineSegmenter.create(ort,{modelUrl:model,executionProviders:['wasm']}).catch(error=>{session=null;throw error});
 const seg=await session,img=new Image();img.src=url;await img.decode();
 const {mask,width,height}=await seg.segment(img);
 if(!mask.some(Boolean))throw Error('No lines detected');
 const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
 const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0,width,height);
 const layer=document.createElement('canvas');layer.width=width;layer.height=height;
 layer.getContext('2d').putImageData(new ImageData(seg.maskToRGBA(mask,190),width,height),0,0);ctx.drawImage(layer,0,0);
 return canvas.toDataURL('image/webp',.85);
}
