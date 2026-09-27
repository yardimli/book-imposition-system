import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
export default defineConfig({root:'frontend',plugins:[react(),tailwindcss()],base:'./',build:{outDir:'../dist',emptyOutDir:true,rollupOptions:{output:{manualChunks:{'pdf-viewer':['pdfjs-dist'],'react-vendor':['react','react-dom']}}}},server:{proxy:{'/api.php':{target:'http://localhost/book-imposition-system',changeOrigin:true},'/sample-interior.pdf':{target:'http://localhost/book-imposition-system',changeOrigin:true}}}});
