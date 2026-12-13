import js from '@eslint/js';
import globals from 'globals';
import react from 'eslint-plugin-react';
export default [{files:['src/travel/**/*.{js,jsx}','tests/**/*.js','playwright.config.js'],languageOptions:{globals:{...globals.browser,...globals.node},parserOptions:{ecmaFeatures:{jsx:true}}},plugins:{react},rules:{...js.configs.recommended.rules,'react/jsx-uses-vars':'error','no-unused-vars':['error',{argsIgnorePattern:'^_'}]}}];
