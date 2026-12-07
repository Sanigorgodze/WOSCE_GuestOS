// Get CSRF token for secure POST requests
const csrf = document.querySelector('meta[name="csrf-token"]').content;


// Get HTML elements
const messages = document.querySelector('#messages');
const pending = document.querySelector('#pending');
const inbox = document.querySelector('#inbox');


// Prevent multiple requests at the same time
let busy = false;


// Display a message in the chat
function bubble(text, role = 'bot') {

    const element = document.createElement('div');

    element.className = 'bubble ' + role;
    element.textContent = text;

    messages.append(element);

    // Scroll to the latest message
    messages.scrollTop = messages.scrollHeight;
}


// Send a POST request to the Flask backend
async function post(url, data) {

    const response = await fetch(url, {

        method: 'POST',

        headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': csrf
        },

        body: JSON.stringify(data)
    });

    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || 'Request failed');
    }

    return result;
}


// Display a pending reservation
function renderPending(reservation) {

    // Remove previous reservation content
    pending.replaceChildren();

    if (!reservation) {
        return;
    }

    // Create reservation confirmation container
    const box = document.createElement('div');

    box.className = 'notice';


    // Display reservation details
    const label = document.createElement('p');

    label.textContent =
        `Confirm ${reservation.party_size} guests ` +
        `on ${reservation.date} at ${reservation.time}?`;

    box.append(label);


    // Available confirmation options
    const options = [
        ['Confirm booking', true],
        ['Decline', false]
    ];


    // Create confirmation buttons
    for (const [text, approved] of options) {

        const button = document.createElement('button');

        button.textContent = text;
        button.className = approved ? '' : 'secondary';


        // Handle confirmation or rejection
        button.onclick = async () => {

            if (busy) {
                return;
            }

            busy = true;

            try {

                const result = await post('/api/confirm', {

                    token: reservation.token,
                    approved: approved
                });

                bubble(result.reply);

                renderPending(result.pending);

            } catch (error) {

                bubble(error.message);

            } finally {

                busy = false;

                await refresh();
            }
        };

        box.append(button);
    }

    pending.append(box);
}


// Refresh customer reservations and inbox
async function refresh() {

    try {

        const response = await fetch('/api/status');

        if (!response.ok) {
            return;
        }

        const result = await response.json();


        // Update pending reservations
        if (!busy) {
            renderPending(result.pending);
        }


        // Clear previous inbox content
        inbox.replaceChildren();


        // Display every inbox message
        for (const message of result.inbox) {

            const element = document.createElement('div');

            element.className = 'item';


            // Message category
            const kind = document.createElement('small');

            kind.textContent = message.kind + ' · simulated';


            // Message content
            const paragraph = document.createElement('p');

            paragraph.textContent = message.body;


            element.append(kind, paragraph);

            inbox.append(element);
        }

    } catch (error) {

        // Connection may be temporarily unavailable
    }
}


// Send a customer message to the AI agent
async function send(text) {

    // Prevent empty messages and simultaneous requests
    if (busy || !text.trim()) {
        return;
    }

    busy = true;


    // Disable send button while processing
    const button = document.querySelector('#send');

    button.disabled = true;


    // Display customer message
    bubble(text, 'user');


    // Display processing indicator
    const wait = document.createElement('div');

    wait.className = 'bubble bot';
    wait.textContent = 'Processing…';

    messages.append(wait);


    try {

        // Send message to Flask
        const result = await post('/api/chat', {
            message: text
        });


        // Remove processing indicator
        wait.remove();


        // Display AI response
        bubble(result.reply);


        // Display reservation proposal if available
        renderPending(result.pending);

    } catch (error) {

        wait.remove();

        bubble(error.message);

    } finally {

        busy = false;

        button.disabled = false;

        await refresh();
    }
}


// Handle chat form submission
document.querySelector('#chat-form').addEventListener(
    'submit',
    event => {

        event.preventDefault();

        const input = document.querySelector('#message');

        if (busy) {
            return;
        }

        send(input.value);

        input.value = '';
    }
);


// Handle predefined message buttons
document.querySelectorAll('[data-text]').forEach(button => {

    button.onclick = () => {

        send(button.dataset.text);
    }
});


// Load initial customer information
refresh();


// Automatically refresh every 5 seconds
setInterval(refresh, 5000);