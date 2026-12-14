const assert = require('node:assert/strict');
class Element {
 constructor(tag=''){this.tag=tag;this.children=[];this.style={};this.listeners={};}
 attachShadow(){this.shadowRoot=new Element('shadow');}
 replaceChildren(){this.children=[];}
 append(child){this.children.push(child);}
 querySelectorAll(tag){return this.children.filter(child=>child.tag===tag);}
 addEventListener(name,fn){this.listeners[name]=fn;}
 dispatchEvent(event){this.lastEvent=event;}
}
global.HTMLElement=Element;
global.CustomEvent=class {constructor(type,options){this.type=type;Object.assign(this,options);}};
global.document={createElement: tag=>new Element(tag)};
const registry=new Map();
global.customElements={get:tag=>registry.get(tag),define:(tag,ctor)=>registry.set(tag,ctor)};
global.window={customCards:[]};
require('../custom_components/wattpilot/frontend/openai-ev-charge-card.js');
const Card=registry.get('openai-ev-charge-card');
const Editor=registry.get('openai-ev-charge-card-editor');
assert.ok(Card);assert.ok(Editor);assert.equal(Card.getStubConfig().type,'custom:openai-ev-charge-card');
assert.equal(Card.getConfigElement().tag,'openai-ev-charge-card-editor');
assert.equal(window.customCards.filter(c=>c.type==='openai-ev-charge-card').length,1);
const editor=new Editor();const old={type:'custom:openai-ev-charge-card',settings_cards:[{type:'entities'}]};editor.setConfig(old);
const pickers=editor.shadowRoot.querySelectorAll('ha-entity-picker');assert.equal(pickers.length,4);
const hass={states:{}};editor.hass=hass;assert.equal(pickers[0].hass,hass);
pickers[0].listeners['value-changed']({detail:{value:'sensor.my_car'}});
assert.equal(editor.lastEvent.type,'config-changed');assert.equal(editor.lastEvent.detail.config.soc_entity,'sensor.my_car');
assert.deepEqual(editor.lastEvent.detail.config.settings_cards,old.settings_cards);
assert.equal(editor.lastEvent.composed,true);assert.equal(editor.lastEvent.bubbles,true);
console.log('Card registration, visual editor, entity selection and existing settings verified');
