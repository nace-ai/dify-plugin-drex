# Privacy

When a Question Classifier node runs, this plugin sends the node's query, its conversation history (when memory is on), its instructions and its category names to Nace's Drex API at `https://console.nace.ai`, together with your Drex API key. Nothing else is sent.

The plugin itself stores and logs nothing. Dify stores the API key and the workflow records. Nace processes the request under its privacy policy: https://www.nace.ai/policies/privacy-policy
