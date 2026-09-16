class GiroMilanoCard extends HTMLElement {
  set hass(hass) {
    if (!this.content) {
      this.innerHTML = `
        <ha-card header="ATM Milano Stop">
          <div class="card-content">
            <div id="stops"></div>
          </div>
        </ha-card>
      `;
      this.content = this.querySelector('div#stops');
    }

    const config = this._config;
    const entities = config.entities || [];
    
    this.content.innerHTML = '';
    
    entities.forEach(entity_id => {
      const state = hass.states[entity_id];
      if (!state) return;
      
      const waitMessage = state.state;
      const lineCode = state.attributes.line_code;
      const lineDescription = state.attributes.line_description;
      const direction = state.attributes.direction;
      const hasBulletins = state.attributes.traffic_bulletins && 
                          state.attributes.traffic_bulletins.length > 0;
      
      const bulletinIcon = hasBulletins ? 
        '<ha-icon icon="mdi:alert" style="color: orange;"></ha-icon>' : '';
      
      this.content.innerHTML += `
        <div class="line-row">
          <div class="line-info">
            <span class="line-badge">${lineCode}</span>
            <span class="line-desc">${lineDescription}</span>
          </div>
          <div class="wait-time">${waitMessage} ${bulletinIcon}</div>
        </div>
      `;
    });
  }

  setConfig(config) {
    if (!config.entities) {
      throw new Error('You need to define entities');
    }
    this._config = config;
  }

  getCardSize() {
    return this._config.entities.length + 1;
  }

  static getStubConfig() {
    return {
      entities: []
    };
  }
}

customElements.define('giromilano-card', GiroMilanoCard);

window.customCards = window.customCards || [];
window.customCards.push({
  type: 'giromilano-card',
  name: 'GiroMilano Card',
  description: 'Card for displaying ATM Milano stop information'
});
