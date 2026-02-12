const slider = document.getElementById('pointsSlider');
const pointsDisplay = document.getElementById('pointsDisplay');
const costDisplay = document.getElementById('costDisplay');
const usernameInput = document.getElementById('username');
const promoInput = document.getElementById('promoCode');
const promoMessage = document.getElementById('promoMessage');

let currentDiscount = 0; // Percentage

// Update displays when slider moves
slider.oninput = function() {
    updateCostDisplay();
}

function updateCostDisplay() {
    const points = parseInt(slider.value);
    pointsDisplay.textContent = points.toLocaleString();
    
    // 100 points = 10c
    let costCents = Math.floor(points * 0.1); 
    
    // Apply discount if any
    if (currentDiscount > 0) {
        costCents = Math.floor(costCents * (1 - currentDiscount / 100));
    }

    if (costCents >= 100) {
        costDisplay.textContent = '$' + (costCents / 100).toFixed(2);
    } else {
        costDisplay.textContent = costCents.toLocaleString() + 'c';
    }
    
    if (currentDiscount > 0) {
        costDisplay.textContent += ` (-${currentDiscount}%)`;
    }
}

async function checkPromo() {
    const code = promoInput.value.trim();
    if (!code) return;

    try {
        const response = await fetch('/api/check_promo', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ code: code })
        });
        const result = await response.json();

        if (result.valid) {
            currentDiscount = result.discount;
            promoMessage.textContent = `Success! ${result.discount}% discount applied.`;
            promoMessage.style.color = '#00ff41';
            updateCostDisplay(); // Update slider price immediately
            
            // Update VIP price visual (simple hack)
            const vipPrice = document.querySelector('.vip-card .price');
            const originalVip = 4.99;
            const newVip = originalVip * (1 - currentDiscount / 100);
            vipPrice.textContent = '$' + newVip.toFixed(2);

        } else {
            currentDiscount = 0;
            promoMessage.textContent = "Invalid promo code.";
            promoMessage.style.color = '#ff4757';
            updateCostDisplay();
            document.querySelector('.vip-card .price').textContent = '$4.99';
        }

    } catch (e) {
        console.error(e);
    }
}

async function buyVIP() {
    const player = usernameInput.value.trim();
    if (!player) {
        alert("Please enter your Minecraft username first!");
        usernameInput.focus();
        return;
    }

    let price = 4.99;
    if (currentDiscount > 0) {
        price = price * (1 - currentDiscount / 100);
    }

    if (!confirm(`Confirm purchase of VIP Rank for $${price.toFixed(2)} for player ${player}?`)) return;

    await processPurchase(player, 'vip', 1);
}

async function buyPoints() {
    const player = usernameInput.value.trim();
    if (!player) {
        alert("Please enter your Minecraft username first!");
        usernameInput.focus();
        return;
    }

    const points = parseInt(slider.value);
    let costCents = Math.floor(points * 0.1);
    
    if (currentDiscount > 0) {
        costCents = Math.floor(costCents * (1 - currentDiscount / 100));
    }

    let costText;
    if (costCents >= 100) {
        costText = '$' + (costCents / 100).toFixed(2);
    } else {
        costText = costCents.toLocaleString() + 'c';
    }

    if (!confirm(`Confirm purchase of ${points} Cookie Points for ${costText} for player ${player}?`)) return;

    await processPurchase(player, 'cookie_points', points);
}

async function processPurchase(player, itemType, amount) {
    let price = 0;

    if (itemType === 'vip') {
        price = 4.99;
        if (currentDiscount > 0) {
            price = price * (1 - currentDiscount / 100);
        }
    } else {
        let costCents = Math.floor(amount * 0.1);
        if (currentDiscount > 0) {
            costCents = Math.floor(costCents * (1 - currentDiscount / 100));
        }
        price = costCents / 100;
    }

    const promoCode = promoInput.value.trim();

    // Redirect to Checkout Page
    window.location.href = `/checkout?player=${player}&item=${itemType}&amount=${amount}&price=${price.toFixed(2)}&promo=${promoCode}`;
}
