import security from "eslint-plugin-security";
import nounsan from "eslint-plugin-no-unsanitized";
export default [{files:["**/page.js"],languageOptions:{ecmaVersion:2023,sourceType:"script",globals:{window:"readonly",document:"readonly",localStorage:"readonly",matchMedia:"readonly",setTimeout:"readonly",clearTimeout:"readonly"}},
plugins:{security,"no-unsanitized":nounsan},
rules:{...security.configs.recommended.rules,"no-unsanitized/property":"error","no-unsanitized/method":"error","no-undef":"error","no-unused-vars":"warn","no-eval":"error","no-implied-eval":"error"}}];
