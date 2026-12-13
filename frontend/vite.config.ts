import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({
 plugins:[react()],
 server:{host:'127.0.0.1',proxy:{'/api':'http://127.0.0.1:8000'}},
 build:{chunkSizeWarningLimit:2000,rollupOptions:{output:{manualChunks(id){
   if(id.includes('plotly'))return 'plotly';
   if(id.includes('three')||id.includes('react-three'))return 'scene';
 }}}}
});
