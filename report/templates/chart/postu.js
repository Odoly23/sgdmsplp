fetch("/API/Report/api/postu/suku/")
.then(response => response.json())

.then(data => {

    const labels = data.label;

    const mane = data.obj.map(item => item[1]);
    const feto = data.obj.map(item => item[2]);
    const total = data.obj.map(item => item[3]);

    const ctx = document.getElementById('chartPostu');

    new Chart(ctx, {

        data: {

            labels: labels,

            datasets: [

                {
                    type: 'bar',

                    label: 'Mane',

                    data: mane,

                    backgroundColor: 'rgba(54, 162, 235, 0.7)',

                    borderColor: 'rgba(54, 162, 235, 1)',

                    borderWidth: 2,

                    borderRadius: 8
                },

                {
                    type: 'bar',

                    label: 'Feto',

                    data: feto,

                    backgroundColor: 'rgba(255, 99, 132, 0.7)',

                    borderColor: 'rgba(255, 99, 132, 1)',

                    borderWidth: 2,

                    borderRadius: 8
                },

                {
                    type: 'line',

                    label: 'Total',

                    data: total,

                    borderColor: 'rgba(255, 206, 86, 1)',

                    backgroundColor: 'rgba(255, 206, 86, 0.3)',

                    borderWidth: 4,

                    tension: 0.5,

                    fill: false,

                    pointBackgroundColor: '#fff',

                    pointBorderColor: 'rgba(255, 206, 86, 1)',

                    pointRadius: 6,

                    pointHoverRadius: 8,

                    pointBorderWidth: 3
                }

            ]
        },

        options: {

            responsive: true,

            interaction: {
                mode: 'index',
                intersect: false
            },

            plugins: {

                legend: {
                    position: 'top'
                },

                tooltip: {
                    enabled: true
                }

            },

            scales: {

                y: {
                    beginAtZero: true,

                    ticks: {
                        precision: 0
                    }
                }

            }

        }

    });

});
